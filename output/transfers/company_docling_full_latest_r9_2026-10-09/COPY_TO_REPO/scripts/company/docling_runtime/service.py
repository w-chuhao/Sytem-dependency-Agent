"""Loopback, authenticated, serial HTTP adapter around bounded offline conversion."""

from email import policy
from email.parser import BytesParser
import hmac
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import threading
import time

from common import FORMATS, MAX_BYTES, MAX_PAGES, PORT, RUNNER, TIMEOUT, VERSION, digest, read_json, runtime_environment


class ConversionFailure(Exception):
    def __init__(self, code, status=422):
        self.code, self.status = code, status


def parse_upload(content_type, body):
    message = BytesParser(policy=policy.default).parsebytes(
        b"Content-Type: " + content_type.encode("ascii") + b"\r\nMIME-Version: 1.0\r\n\r\n" + body)
    if message.get_content_type() != "multipart/form-data" or not message.is_multipart() or message.defects:
        raise ConversionFailure("bad_request", 400)
    files, fields = [], {}
    for part in message.iter_parts():
        if part.is_multipart() or part.defects:
            raise ConversionFailure("bad_request", 400)
        name = part.get_param("name", header="content-disposition")
        if name == "files":
            files.append((part.get_filename() or "", part.get_payload(decode=True)))
        elif name in {"from_formats", "to_formats", "image_export_mode", "do_ocr", "do_table_structure", "abort_on_error"}:
            fields[name] = part.get_content()
        else:
            raise ConversionFailure("unsupported_options", 400)
    if len(files) != 1:
        raise ConversionFailure("one_file_required", 400)
    filename, content = files[0]
    suffix = Path(filename.replace("\\", "/")).suffix.lower()
    if suffix not in FORMATS:
        raise ConversionFailure("unsupported_format", 415)
    expected = {"from_formats": FORMATS[suffix], "to_formats": "json", "image_export_mode": "placeholder",
                "do_ocr": "true", "do_table_structure": "true", "abort_on_error": "true"}
    if any(str(value).strip() != expected[key] for key, value in fields.items()):
        raise ConversionFailure("unsupported_options", 400)
    if not content or len(content) > MAX_BYTES:
        raise ConversionFailure("file_size", 413)
    return suffix, content


class Converter:
    def __init__(self, root, python, runner=RUNNER, timeout=TIMEOUT):
        self.root, self.python, self.runner, self.timeout = Path(root), python, runner, timeout
        self.serial = threading.Lock()
        self.child_lock = threading.Lock()
        self.child = None
        self.stopping = False
        self.pdf_ready = False
        self.model_hash = None
        self.environment = read_json(self.root / "installed.json") or {}

    def stop(self):
        with self.child_lock:
            self.stopping = True
            if self.child and self.child.poll() is None:
                self.child.kill()
                self.child.wait(timeout=10)

    def run_child(self, command):
        """Track probes as well as conversions so shutdown never abandons a child."""
        with self.child_lock:
            if self.stopping:
                raise ConversionFailure("unavailable", 503)
            self.child = subprocess.Popen(command, env=runtime_environment(self.root),
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            child = self.child
        try:
            child.wait(timeout=self.timeout)
            return child.returncode
        except subprocess.TimeoutExpired:
            child.kill()
            child.wait()
            raise ConversionFailure("timeout", 504)
        finally:
            with self.child_lock:
                self.child = None

    def convert(self, suffix, content):
        if FORMATS[suffix] in {"pdf", "image"} and not self.pdf_ready:
            raise ConversionFailure("missing_models", 503)
        if not self.serial.acquire(blocking=False):
            raise ConversionFailure("busy", 429)
        try:
            with tempfile.TemporaryDirectory(dir=self.root / "tmp", prefix="conversion-") as temporary:
                folder = Path(temporary)
                source, output = folder / ("input" + suffix), folder / "result.json"
                source.write_bytes(content)
                options = {"version": VERSION, "format": FORMATS[suffix], "artifacts": str(self.root / "models"),
                           "languages": ["en"], "threads": 2, "maxBytes": MAX_BYTES, "maxPages": MAX_PAGES,
                           "source": str(source), "output": str(output)}
                request = folder / "request.json"
                request.write_text(json.dumps(options), encoding="utf-8")
                returncode = self.run_child([str(self.python), str(self.runner), str(request)])
                if not output.is_file() or output.stat().st_size > 100_000_000:
                    raise ConversionFailure("invalid_result")
                result = read_json(output)
                if returncode or not isinstance(result, dict) or result.get("status") != "success":
                    raise ConversionFailure("conversion_failed")
                if not isinstance(result.get("document"), dict) or result.get("warningCount", 0):
                    raise ConversionFailure("incomplete_conversion")
                return {"status": "success", "document": {"json_content": result["document"]},
                        "processing_time": result.get("processingSeconds"), "errors": [],
                        "converter": self.provenance()}
        finally:
            self.serial.release()

    def provenance(self):
        return {"implementation": "company-temporary-python-r3", "version": VERSION, "device": "cpu",
                "languages": ["en"], "threads": 2, "maxPages": MAX_PAGES, "maxBytes": MAX_BYTES,
                "ocr": True, "tables": True, "remoteServices": False,
                "dependencyFingerprint": self.environment.get("lockSha256"), "modelFingerprint": self.model_hash}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_args):
        pass  # Never log document names, request bodies or authentication headers.

    def setup(self):
        super().setup()
        self.connection.settimeout(30)

    def reply(self, status, payload):
        content = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Connection", "close")
        self.end_headers()
        self.wfile.write(content)

    def authorized(self):
        # Reject browser-origin requests even from another local application.
        if self.headers.get("Origin") or not hmac.compare_digest(self.headers.get("X-Api-Key", ""), self.server.token):
            self.reply(401, {"error": "unauthorized"})
            return False
        return True

    def do_GET(self):
        if not self.authorized():
            return
        if self.path != "/health":
            self.reply(404, {"error": "not_found"})
            return
        self.reply(200, {"service": "company-docling-r3", "live": True, "basicReady": self.server.basic_ready,
                         "pdfReady": self.server.converter.pdf_ready, "instance": self.server.instance,
                         "converter": self.server.converter.provenance()})

    def do_POST(self):
        if not self.authorized():
            return
        if self.path != "/v1/convert/file":
            self.reply(404, {"error": "not_found"})
            return
        # Bound readers too, before allocating a multipart request body.
        if not self.server.readers.acquire(blocking=False):
            self.reply(429, {"error": "busy"})
            return
        try:
            lengths = self.headers.get_all("Content-Length", [])
            if self.headers.get("Transfer-Encoding") or len(lengths) != 1:
                raise ConversionFailure("content_length_required", 411)
            length = int(lengths[0])
            if not 0 < length <= MAX_BYTES + 65536:
                raise ConversionFailure("file_size", 413)
            body = self.rfile.read(length)
            if len(body) != length:
                raise ConversionFailure("bad_request", 400)
            suffix, content = parse_upload(self.headers.get("Content-Type", ""), body)
            self.reply(200, self.server.converter.convert(suffix, content))
        except ConversionFailure as error:
            self.reply(error.status, {"status": "failure", "error": error.code})
        except (ValueError, UnicodeError):
            self.reply(400, {"status": "failure", "error": "bad_request"})
        except Exception:
            self.reply(503, {"status": "failure", "error": "unavailable"})
        finally:
            self.server.readers.release()


def main(root, config, instance):
    from smoke import smoke
    root = Path(root)
    converter = Converter(root, sys.executable)
    stopped = threading.Event()
    def stop(_signum, _frame):
        stopped.set()
    def stop_child():
        stopped.wait()
        converter.stop()
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    threading.Thread(target=stop_child, daemon=True).start()
    probe_command = [sys.executable, str(Path(__file__).with_name("probe.py"))]
    if converter.run_child(probe_command):
        raise ValueError("Dependency/CPU probe failed.")
    manifest = read_json(root / "models-manifest.json")
    if manifest:
        try:
            if all(digest(root / "models" / name) == checksum for name, checksum in manifest.items()):
                if converter.run_child([*probe_command, str(root / "models")]) == 0:
                    converter.pdf_ready = True
                    converter.model_hash = digest(root / "models-manifest.json")
        except Exception:
            pass  # Basic formats remain usable; health explicitly reports PDF unavailable.
    token = next(line.split("=", 1)[1] for line in Path(config).read_text().splitlines()
                 if line.startswith("DOCLING_API_KEY="))
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    server.converter, server.token, server.instance = converter, token, instance
    server.readers, server.basic_ready = threading.BoundedSemaphore(2), False
    server.timeout = 0.5
    # The same HTTP path used by the evidence worker must pass before basicReady.
    def readiness():
        try:
            smoke(token, quiet=True)
            server.basic_ready = True
        except Exception:
            stopped.set()
    threading.Thread(target=readiness, daemon=True).start()
    try:
        while not stopped.is_set():
            server.handle_request()
    finally:
        converter.stop()
        server.server_close()


if __name__ == "__main__":
    os.umask(0o077)
    try:
        main(*sys.argv[1:])
    except Exception:
        print("Converter startup failed. Check port 5001, dependencies and runtime status.", flush=True)
        sys.exit(1)
