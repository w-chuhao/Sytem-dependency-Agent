"""Generate tiny synthetic documents without needing document-generation packages."""

from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parent
PHRASE = "Payment gateway recovery procedure"


def main():
    directory = ROOT / "samples"
    directory.mkdir(exist_ok=True)
    (directory / "runbook.md").write_text(f"# Runbook\n\n{PHRASE}\n\n| System | Action |\n| --- | --- |\n| PaymentGateway | Restart service |\n", encoding="utf-8")
    (directory / "runbook.html").write_text(f"<!DOCTYPE html><html><body><h1>Runbook</h1><p>{PHRASE}</p><table><tr><th>System</th><th>Action</th></tr><tr><td>PaymentGateway</td><td>Restart service</td></tr></table></body></html>", encoding="utf-8")
    with ZipFile(directory / "runbook.docx", "w", ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>')
        archive.writestr("_rels/.rels", '<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
        archive.writestr("word/document.xml", f'<?xml version="1.0"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>Runbook</w:t></w:r></w:p><w:p><w:r><w:t>{PHRASE}</w:t></w:r></w:p><w:p><w:r><w:t>PaymentGateway: Restart service</w:t></w:r></w:p><w:sectPr/></w:body></w:document>')
    # A real one-page text PDF; this is not a scanned/OCR sample.
    stream = f"BT /F1 16 Tf 50 750 Td ({PHRASE}) Tj 0 -35 Td /F1 12 Tf (PaymentGateway: Restart service) Tj ET".encode("ascii")
    objects = [b"<< /Type /Catalog /Pages 2 0 R >>", b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>", b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>", b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>", b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream"]
    pdf = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for index, body in enumerate(objects, 1):
        offsets.append(len(pdf))
        pdf.extend(f"{index} 0 obj\n".encode() + body + b"\nendobj\n")
    xref = len(pdf)
    pdf.extend(f"xref\n0 {len(objects)+1}\n0000000000 65535 f \n".encode())
    for offset in offsets[1:]:
        pdf.extend(f"{offset:010d} 00000 n \n".encode())
    pdf.extend(f"trailer\n<< /Size {len(objects)+1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode())
    (directory / "runbook.pdf").write_bytes(pdf)
    print("PASS: generated Markdown, HTML, DOCX and text PDF samples in", directory)


if __name__ == "__main__":
    main()
