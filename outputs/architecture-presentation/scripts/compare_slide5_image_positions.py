from __future__ import annotations

import sys
import zipfile
from xml.etree import ElementTree as ET


A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
P_NS = "http://schemas.openxmlformats.org/presentationml/2006/main"


def positions(path: str) -> list[tuple[str | None, str | None, str | None, str | None]]:
    with zipfile.ZipFile(path) as zf:
        root = ET.fromstring(zf.read("ppt/slides/slide5.xml"))
    result = []
    for pic in root.findall(f".//{{{P_NS}}}pic"):
        xfrm = pic.find(f".//{{{A_NS}}}xfrm")
        off = xfrm.find(f"{{{A_NS}}}off") if xfrm is not None else None
        ext = xfrm.find(f"{{{A_NS}}}ext") if xfrm is not None else None
        result.append((
            off.attrib.get("x") if off is not None else None,
            off.attrib.get("y") if off is not None else None,
            ext.attrib.get("cx") if ext is not None else None,
            ext.attrib.get("cy") if ext is not None else None,
        ))
    return result


before, after = sys.argv[1], sys.argv[2]
before_positions = positions(before)
after_positions = positions(after)
print(f"before={before_positions}")
print(f"after={after_positions}")
print(f"unchanged={before_positions == after_positions}")
