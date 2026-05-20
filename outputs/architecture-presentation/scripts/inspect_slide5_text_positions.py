from __future__ import annotations

import zipfile
from xml.etree import ElementTree as ET


PPT = "system dependency presentation.pptx"
P_NS = "http://schemas.openxmlformats.org/presentationml/2006/main"
A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"


with zipfile.ZipFile(PPT) as zf:
    xml = zf.read("ppt/slides/slide5.xml")

root = ET.fromstring(xml)
for sp in root.findall(f".//{{{P_NS}}}sp"):
    texts = [node.text or "" for node in sp.findall(f".//{{{A_NS}}}t")]
    if not texts:
        continue
    text = " ".join(texts)
    c_nv_pr = sp.find(f".//{{{P_NS}}}cNvPr")
    name = c_nv_pr.attrib.get("name") if c_nv_pr is not None else ""
    xfrm = sp.find(f".//{{{A_NS}}}xfrm")
    if xfrm is None:
        print(name, text, "no-xfrm")
        continue
    off = xfrm.find(f"{{{A_NS}}}off")
    ext = xfrm.find(f"{{{A_NS}}}ext")
    print(name, "|", text, "|", off.attrib if off is not None else {}, "|", ext.attrib if ext is not None else {})
