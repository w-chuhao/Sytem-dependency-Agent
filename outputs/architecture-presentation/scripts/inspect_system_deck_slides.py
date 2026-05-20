from __future__ import annotations

import html
import re
import zipfile
from xml.etree import ElementTree as ET


PPT = "system dependency presentation.pptx"


with zipfile.ZipFile(PPT) as zf:
    for name in ["ppt/slides/slide3.xml", "ppt/slides/slide4.xml", "ppt/slides/slide5.xml"]:
        xml = zf.read(name).decode("utf-8")
        print(f"--- {name} TEXT ---")
        print(" | ".join(html.unescape(text) for text in re.findall(r"<a:t>(.*?)</a:t>", xml)))
        print(f"--- {name} PICS ---")
        root = ET.fromstring(xml)
        for pic in root.findall(".//{http://schemas.openxmlformats.org/presentationml/2006/main}pic"):
            xfrm = pic.find(".//{http://schemas.openxmlformats.org/drawingml/2006/main}xfrm")
            if xfrm is None:
                print("no-pos")
                continue
            off = xfrm.find("{http://schemas.openxmlformats.org/drawingml/2006/main}off")
            ext = xfrm.find("{http://schemas.openxmlformats.org/drawingml/2006/main}ext")
            print((off.attrib.get("x"), off.attrib.get("y"), ext.attrib.get("cx"), ext.attrib.get("cy")))
