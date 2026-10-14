"""Company temporary converter boundary and lifecycle regressions; no Nexus calls."""

import importlib
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
from types import SimpleNamespace

import httpx
import pytest

RUNTIME = Path(__file__).resolve().parents[2] / "scripts/company/docling_runtime"
sys.path.insert(0, str(RUNTIME))
common = importlib.import_module("common")
installer = importlib.import_module("install")
server = importlib.import_module("service")
manager = importlib.import_module("manager")
smoke_module = importlib.import_module("smoke")

from backend.app.services.evidence.conversion.client import DoclingClient


@pytest.fixture
def converter(tmp_path):
    common.runtime_environment(tmp_path)
    runner = tmp_path / "runner.py"
    runner.write_text('''import json,os,sys
from pathlib import Path
r=json.loads(Path(sys.argv[1]).read_text())
assert 'AI_MODEL_API_KEY' not in os.environ and 'POSTGRES_DSN' not in os.environ
assert os.environ['CUDA_VISIBLE_DEVICES']==''
assert os.environ['HF_HUB_OFFLINE']=='1'
assert r['threads']==2 and r['maxPages']==200
Path(r['output']).write_text(json.dumps({'status':'success','document':{'texts':[{'text':'Payment gateway recovery procedure'}]},'warningCount':0}))
''', encoding="utf-8")
    return server.Converter(tmp_path, sys.executable, runner=runner, timeout=5)


@pytest.fixture
def http_service(converter):
    instance = server.ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
    instance.converter, instance.token, instance.instance = converter, "test-secret", "instance"
    instance.basic_ready = True
    instance.readers = threading.BoundedSemaphore(2)
    thread = threading.Thread(target=instance.serve_forever, daemon=True)
    thread.start()
    yield instance, f"http://127.0.0.1:{instance.server_port}"
    instance.shutdown()
    converter.stop()
    instance.server_close()
    thread.join()


def settings():
    return SimpleNamespace(docling_api_key="test-secret", docling_http_runtime="company-temporary-python-r3", docling_version="2.92.0")


def test_real_http_adapter_matches_application_client(http_service, tmp_path, monkeypatch):
    monkeypatch.setenv("AI_MODEL_API_KEY", "private")
    monkeypatch.setenv("POSTGRES_DSN", "private")
    _, url = http_service
    source = tmp_path / "test.md"
    source.write_text("body")
    with httpx.Client(base_url=url, trust_env=False) as client:
        result = DoclingClient(settings(), client).convert(source, "../../test.md")
    assert result["_conversion"]["runtime"]["version"] == "2.92.0"
    assert result["texts"][0]["text"] == smoke_module.PHRASE
    assert list((tmp_path / "tmp").iterdir()) == []


@pytest.mark.parametrize("headers,expected", [({}, 401), ({"X-Api-Key": "wrong"}, 401),
    ({"X-Api-Key": "test-secret", "Origin": "http://other-app"}, 401),
    ({"X-Api-Key": "test-secret"}, 200)])
def test_health_auth_and_distinct_pdf_readiness(http_service, headers, expected):
    _, url = http_service
    response = httpx.get(url + "/health", headers=headers, trust_env=False)
    assert response.status_code == expected
    if expected == 200:
        assert response.json()["basicReady"] is True
        assert response.json()["pdfReady"] is False


@pytest.mark.parametrize("name,body,expected", [("file.pdf", b"pdf", 503), ("file.zip", b"zip", 415),
                                                ("file.md", b"", 413)])
def test_rejected_formats_and_missing_models(http_service, name, body, expected):
    _, url = http_service
    response = httpx.post(url + "/v1/convert/file", headers={"X-Api-Key": "test-secret"},
                          files={"files": (name, body)}, trust_env=False)
    assert response.status_code == expected


def test_malformed_options_and_multiple_files(http_service):
    _, url = http_service
    for kwargs in [{"files": [("files", ("a.md", b"a")), ("files", ("b.md", b"b"))]},
                   {"files": {"files": ("a.md", b"a")}, "data": {"abort_on_error": "false"}},
                   {"content": b"invalid", "headers": {"Content-Type": "multipart/form-data; boundary=x"}}]:
        headers = {"X-Api-Key": "test-secret", **kwargs.pop("headers", {})}
        assert httpx.post(url + "/v1/convert/file", headers=headers, trust_env=False, **kwargs).status_code == 400


def test_bounded_input_before_body_read(http_service):
    _, url = http_service
    import socket
    host, port = "127.0.0.1", int(url.rsplit(":", 1)[1])
    with socket.create_connection((host, port), timeout=5) as connection:
        connection.sendall(b"POST /v1/convert/file HTTP/1.1\r\nHost: localhost\r\nX-Api-Key: test-secret\r\nContent-Length: 999999999\r\n\r\n")
        assert b"413" in connection.recv(1024)


def test_serial_conversion_busy(converter):
    converter.serial.acquire()
    try:
        with pytest.raises(server.ConversionFailure) as error:
            converter.convert(".md", b"body")
        assert error.value.status == 429
    finally:
        converter.serial.release()


def test_hard_timeout_and_scratch_cleanup(converter):
    converter.runner.write_text("import time; time.sleep(60)")
    converter.timeout = .15
    with pytest.raises(server.ConversionFailure) as error:
        converter.convert(".md", b"body")
    assert error.value.status == 504
    assert converter.child is None
    assert not list((converter.root / "tmp").iterdir())


@pytest.mark.parametrize("result", [{"status": "partial_success", "document": {}},
    {"status": "success", "document": {}, "warningCount": 1}, {"status": "success", "document": None}])
def test_incomplete_results_never_succeed(converter, result):
    converter.runner.write_text("import json,sys\nfrom pathlib import Path\nr=json.loads(Path(sys.argv[1]).read_text())\n"
        + f"Path(r['output']).write_text({json.dumps(json.dumps(result))})")
    with pytest.raises(server.ConversionFailure):
        converter.convert(".md", b"body")


def test_shutdown_terminates_active_child(converter):
    import time
    converter.runner.write_text("import time; time.sleep(60)")
    errors = []
    def execute():
        try:
            converter.convert(".md", b"body")
        except server.ConversionFailure as error:
            errors.append(error)
    thread = threading.Thread(target=execute)
    thread.start()
    deadline = time.monotonic() + 5
    while converter.child is None and time.monotonic() < deadline:
        time.sleep(.01)
    converter.stop()
    thread.join(timeout=5)
    assert not thread.is_alive() and errors


def test_pip_tls_workaround_preserves_settings_without_global_write(tmp_path, monkeypatch):
    for name in ["PIP_INDEX_URL", "PIP_EXTRA_INDEX_URL", "PIP_CERT", "PIP_CLIENT_CERT", "PIP_PROXY"]:
        monkeypatch.delenv(name, raising=False)
    config = {"global.index-url": "https://user:secret@nexus.ngine.htd.gov.sg/repository/public/simple/",
              "install.extra-index-url": "https://nexus.ngine.htd.gov.sg/extra/simple/",
              "global.cert": "/company/ca.crt", "global.client-cert": "/company/client.pem",
              "global.proxy": "http://company-proxy:8080", "global.trusted-host": "nexus.ngine.htd.gov.sg"}
    monkeypatch.setattr(installer, "pip_config", lambda key: config.get(key, ""))
    monkeypatch.setenv("PIP_TRUSTED_HOST", "nexus.ngine.htd.gov.sg")
    env = installer.nexus_environment(tmp_path)
    assert env["PIP_CERT"] == "/company/ca.crt" and env["PIP_CLIENT_CERT"] == "/company/client.pem"
    assert env["PIP_PROXY"] == "http://company-proxy:8080"
    assert env["PIP_CONFIG_FILE"] == os.devnull and "PIP_TRUSTED_HOST" not in env
    assert os.environ["PIP_TRUSTED_HOST"] == "nexus.ngine.htd.gov.sg"
    assert "secret" in env["PIP_INDEX_URL"]


def test_public_extra_index_fails_closed(tmp_path, monkeypatch):
    monkeypatch.setenv("PIP_INDEX_URL", "https://nexus.ngine.htd.gov.sg/simple/")
    monkeypatch.setenv("PIP_EXTRA_INDEX_URL", "https://pypi.org/simple/")
    monkeypatch.setattr(installer, "pip_config", lambda key: "")
    with pytest.raises(ValueError, match="HTTPS company Nexus"):
        installer.nexus_environment(tmp_path)


@pytest.mark.parametrize("text,expected", [("certificate verify failed", "TLS"), ("401 Unauthorized", "authentication"),
    ("No matching distribution", "pinned package"), ("Disk quota exceeded", "quota")])
def test_install_errors_are_distinct_and_redacted(text, expected):
    message = installer.failure_message(text + " https://user:secret@nexus.ngine.htd.gov.sg/simple")
    assert expected in message and "secret" not in message


def test_pid_reuse_does_not_kill_unrelated_process(tmp_path, monkeypatch):
    common.atomic_text(tmp_path / "service.json", json.dumps({"pid": 42, "start": "original"}))
    monkeypatch.setattr(manager, "process_identity", lambda pid: "different")
    monkeypatch.setattr(manager.os, "kill", lambda *args: pytest.fail("Must not kill reused PID"))
    manager.stop(tmp_path)


def test_unrelated_port_owner_not_stopped(tmp_path, monkeypatch):
    with server.ThreadingHTTPServer(("127.0.0.1", 0), server.Handler) as occupied:
        monkeypatch.setattr(manager, "PORT", occupied.server_port)
        monkeypatch.setattr(manager, "ensure_runtime", lambda *args: pytest.fail("Must check port before installing"))
        with pytest.raises(ValueError, match="occupied"):
            manager.start(tmp_path, "test")


def test_http_runtime_mismatch_is_rejected(tmp_path):
    source = tmp_path / "file.md"
    source.write_text("body")
    with httpx.Client(base_url="http://converter", transport=httpx.MockTransport(lambda request:
        httpx.Response(200, json={"status": "success", "document": {"json_content": {}},
                                 "converter": {"version": "1.36.0"}}))) as client:
        with pytest.raises(ValueError, match="mismatch"):
            DoclingClient(settings(), client).convert(source, "file.md")


def test_interrupted_install_resume_lock_capture_reuse_and_reconstruction(tmp_path, monkeypatch):
    root, records = tmp_path / "runtime", tmp_path / "records"
    root.mkdir()
    records.mkdir()
    (root / ".venv/bin").mkdir(parents=True)
    (root / ".venv/bin/python").touch()
    (root / "installing.txt").write_text("interrupted")
    calls = []
    inventory = {"python": sys.version.split()[0], "packages": ["docling-slim==2.92.0", "torch==2.13.0"],
                 "torch": "2.13.0", "torchvision": "0.28.0", "device": "cpu"}
    monkeypatch.setattr(installer, "nexus_environment", lambda root: {})
    monkeypatch.setattr(installer.shutil, "disk_usage", lambda root: SimpleNamespace(free=100 * 1024**3))
    monkeypatch.setattr(installer, "checked", lambda command, env: calls.append(command))
    monkeypatch.setattr(installer, "probe", lambda *args: inventory)
    installer.ensure_runtime(root, records)
    assert not (root / "installing.txt").exists()
    assert (root / "installed.json").exists()
    assert (records / "requirements-installed.txt").read_text().splitlines() == inventory["packages"]
    assert not any("venv" in command for command in calls)
    calls.clear()
    installer.ensure_runtime(root, records)
    assert calls == []  # A verified environment must not download on start.
    restored = tmp_path / "restored"
    restored.mkdir()
    installer.ensure_runtime(restored, records)
    assert any(str(records / "requirements-installed.txt") in command for command in calls)


def test_failed_install_never_marks_runtime_ready(tmp_path, monkeypatch):
    records = tmp_path / "records"
    records.mkdir()
    monkeypatch.setattr(installer, "nexus_environment", lambda root: {})
    monkeypatch.setattr(installer.shutil, "disk_usage", lambda root: SimpleNamespace(free=100 * 1024**3))
    def fail(*args):
        raise ValueError("installation interrupted")
    monkeypatch.setattr(installer, "checked", fail)
    with pytest.raises(ValueError, match="interrupted"):
        installer.ensure_runtime(tmp_path, records)
    assert (tmp_path / "installing.txt").exists()
    assert not (tmp_path / "installed.json").exists()


def test_saved_artifact_survives_converter_unavailability(tmp_path, monkeypatch):
    from backend.tests.test_docling_conversion import build_service, document
    from backend.app.services.evidence.conversion.preparation import DocumentPreparationService
    service = build_service(tmp_path)
    service.settings.docling_http_runtime = "company-temporary-python-r3"
    service.settings.docling_version = "2.92.0"
    monkeypatch.setattr(DoclingClient, "convert", lambda *args: document())
    service.preview_upload(user_id="u", scope_id="team", category_slug="general_document", filename="runbook.md", content_type="", content=b"body")
    job = next(iter(service.repository.jobs.values()))
    source = service.repository.sources[job["source_id"]]
    DocumentPreparationService(service).process(job, source)
    monkeypatch.setattr(DoclingClient, "convert", lambda *args: pytest.fail("Saved persistent artifact must be reused"))
    DocumentPreparationService(service).process(job, source)
    assert source["metadata"]["conversion"]["version"] == "2.92.0"


@pytest.mark.skipif(not os.environ.get("DOCLING_TEST_PYTHON"), reason="Optional real Docling interpreter")
def test_real_md_html_docx_through_http(http_service, monkeypatch):
    instance, _ = http_service
    instance.converter.python = os.environ["DOCLING_TEST_PYTHON"]
    instance.converter.runner = common.RUNNER
    instance.converter.timeout = common.TIMEOUT
    monkeypatch.setattr(smoke_module, "PORT", instance.server_port)
    smoke_module.smoke("test-secret")
