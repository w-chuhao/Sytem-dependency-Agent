from __future__ import annotations

import shutil
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

from create_ai_architecture_slide import inches, rect_shape, text_shape


ROOT = Path(__file__).resolve().parents[3]
TARGET_DECK = ROOT / "system dependency presentation.pptx"
SLIDE = "ppt/slides/slide5.xml"
P_NS = "http://schemas.openxmlformats.org/presentationml/2006/main"
A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"

ET.register_namespace("p", P_NS)
ET.register_namespace("a", A_NS)


def remove_vs_text_shape(xml: str) -> str:
    root = ET.fromstring(xml)
    tree = root.find(f".//{{{P_NS}}}spTree")
    if tree is None:
        return xml
    for child in list(tree):
        if child.tag != f"{{{P_NS}}}sp":
            continue
        texts = [node.text or "" for node in child.findall(f".//{{{A_NS}}}t")]
        if texts == ["VS"]:
            tree.remove(child)
            break
    return ET.tostring(root, encoding="unicode")


def line_shape(shape_id: int, name: str, x: float, y: float, w: float, h: float, color: str) -> str:
    return f"""
      <p:sp>
        <p:nvSpPr><p:cNvPr id="{shape_id}" name="{name}"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>
        <p:spPr>
          <a:xfrm><a:off x="{inches(x)}" y="{inches(y)}"/><a:ext cx="{inches(w)}" cy="{inches(h)}"/></a:xfrm>
          <a:prstGeom prst="line"><a:avLst/></a:prstGeom>
          <a:noFill/>
          <a:ln w="19050"><a:solidFill><a:srgbClr val="{color}"/></a:solidFill></a:ln>
        </p:spPr>
        <p:txBody><a:bodyPr/><a:lstStyle/><a:p/></p:txBody>
      </p:sp>"""


def inject(xml: str, additions: list[str]) -> str:
    return xml.replace("</p:spTree>", "\n".join(additions) + "\n</p:spTree>", 1)


def update_slide(xml: str) -> str:
    xml = remove_vs_text_shape(xml)
    sid = 1100
    additions = [
        rect_shape(sid, "VS outer glow", 5.29, 2.47, 1.43, 1.43, "EAFBF7", "B9EFE2", "ellipse"),
        rect_shape(sid + 1, "VS badge", 5.44, 2.62, 1.13, 1.13, "15122D", "3418C9", "ellipse"),
        text_shape(sid + 2, "VS badge text", 5.69, 2.98, 0.62, 0.18, "VS", 18, "FFFFFF", True, "ctr"),
        rect_shape(sid + 3, "VS left accent dot", 5.04, 3.05, 0.14, 0.14, "46D7E8", "46D7E8", "ellipse"),
        rect_shape(sid + 4, "VS right accent dot", 6.83, 3.05, 0.14, 0.14, "D9A441", "D9A441", "ellipse"),
        rect_shape(sid + 5, "VS top accent dot", 5.93, 2.18, 0.12, 0.12, "3418C9", "3418C9", "ellipse"),
        rect_shape(sid + 6, "VS bottom accent dot", 5.93, 3.92, 0.12, 0.12, "2FAF7A", "2FAF7A", "ellipse"),
        line_shape(sid + 7, "VS left connector", 4.66, 3.16, 0.55, 0, "DDE1F0"),
        line_shape(sid + 8, "VS right connector", 6.78, 3.16, 0.55, 0, "DDE1F0"),
        rect_shape(sid + 9, "VS lower soft block", 5.32, 4.24, 1.34, 0.22, "F2F0FF", "D7D1FF", "roundRect"),
    ]
    return inject(xml, additions)


def main() -> None:
    if not TARGET_DECK.exists():
        raise FileNotFoundError(TARGET_DECK)

    backup = TARGET_DECK.with_suffix(".before-slide5-vs-design.pptx")
    if not backup.exists():
        shutil.copyfile(TARGET_DECK, backup)

    temp_deck = TARGET_DECK.with_suffix(".slide5-vs.tmp.pptx")
    with zipfile.ZipFile(TARGET_DECK, "r") as source_zip:
        entries = {entry.filename: source_zip.read(entry.filename) for entry in source_zip.infolist()}

    entries[SLIDE] = update_slide(entries[SLIDE].decode("utf-8")).encode("utf-8")

    with zipfile.ZipFile(temp_deck, "w", compression=zipfile.ZIP_DEFLATED) as out_zip:
        for name, data in entries.items():
            out_zip.writestr(name, data)

    temp_deck.replace(TARGET_DECK)
    print(TARGET_DECK)
    print("Updated slide 5 VS design only")
    print(f"Backup: {backup}")


if __name__ == "__main__":
    main()
