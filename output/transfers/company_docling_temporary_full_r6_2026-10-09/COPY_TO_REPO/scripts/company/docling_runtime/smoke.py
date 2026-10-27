"""Synthetic basic-format checks through the actual local HTTP boundary."""

import io
import json
import urllib.request
import uuid
import zipfile

from common import PORT

PHRASE = "Payment gateway recovery procedure"


def samples():
    yield ".md", ("# Runbook\n\n" + PHRASE + "\n\n| System | State |\n| --- | --- |\n| Payments | Ready |\n").encode()
    yield ".html", ("<html><body><h1>Runbook</h1><p>" + PHRASE + "</p><table><tr><th>System</th><th>State</th></tr><tr><td>Payments</td><td>Ready</td></tr></table></body></html>").encode()
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("[Content_Types].xml", '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>')
        archive.writestr("_rels/.rels", '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
        archive.writestr("word/document.xml", '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>' + PHRASE + '</w:t></w:r></w:p></w:body></w:document>')
    yield ".docx", buffer.getvalue()


def request(path, token, body=None, content_type=None):
    headers = {"X-Api-Key": token}
    if content_type:
        headers["Content-Type"] = content_type
    req = urllib.request.Request(f"http://127.0.0.1:{PORT}" + path, data=body, headers=headers)
    with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req, timeout=610) as response:
        return json.load(response)


def smoke(token, quiet=False):
    for suffix, content in samples():
        boundary = uuid.uuid4().hex
        body = (f'--{boundary}\r\nContent-Disposition: form-data; name="files"; filename="smoke{suffix}"\r\nContent-Type: application/octet-stream\r\n\r\n'.encode()
                + content + f"\r\n--{boundary}--\r\n".encode())
        payload = request("/v1/convert/file", token, body, "multipart/form-data; boundary=" + boundary)
        document = payload["document"]["json_content"]
        text = "\n".join(item.get("text", "") for item in document.get("texts", []))
        if payload.get("status") != "success" or PHRASE not in text:
            raise ValueError("Basic-format HTTP smoke check failed.")
        if suffix in {".md", ".html"} and not document.get("tables"):
            raise ValueError("Structured table smoke check failed.")
        if not quiet:
            print("PASS:", suffix, "through HTTP; expected text and table checks.")
