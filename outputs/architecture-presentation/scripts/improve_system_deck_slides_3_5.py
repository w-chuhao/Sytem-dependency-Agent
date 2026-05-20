from __future__ import annotations

import shutil
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

from create_ai_architecture_slide import inches, rect_shape, text_shape


ROOT = Path(__file__).resolve().parents[3]
TARGET_DECK = ROOT / "system dependency presentation.pptx"
SOURCE_BACKUP = TARGET_DECK.with_suffix(".before-slides-3-5-design.pptx")
P_NS = "http://schemas.openxmlformats.org/presentationml/2006/main"
A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"

ET.register_namespace("p", P_NS)
ET.register_namespace("a", A_NS)


def line_shape(shape_id: int, name: str, x1: float, y1: float, x2: float, y2: float, color: str, width: int = 19050) -> str:
    return f"""
      <p:cxnSp>
        <p:nvCxnSpPr><p:cNvPr id="{shape_id}" name="{name}"/><p:cNvCxnSpPr/><p:nvPr/></p:nvCxnSpPr>
        <p:spPr>
          <a:xfrm>
            <a:off x="{inches(min(x1, x2))}" y="{inches(min(y1, y2))}"/>
            <a:ext cx="{inches(abs(x2 - x1))}" cy="{inches(abs(y2 - y1))}"/>
          </a:xfrm>
          <a:prstGeom prst="line"><a:avLst/></a:prstGeom>
          <a:ln w="{width}">
            <a:solidFill><a:srgbClr val="{color}"/></a:solidFill>
            <a:tailEnd type="none"/>
            <a:headEnd type="triangle"/>
          </a:ln>
        </p:spPr>
      </p:cxnSp>"""


def inject(xml: str, additions: list[str]) -> str:
    return xml.replace("</p:spTree>", "\n".join(additions) + "\n</p:spTree>", 1)


def remove_text_shapes(xml: str, remove_texts: set[str]) -> str:
    root = ET.fromstring(xml)
    tree = root.find(f".//{{{P_NS}}}spTree")
    if tree is None:
        return xml
    for child in list(tree):
        if child.tag != f"{{{P_NS}}}sp":
            continue
        texts = [node.text or "" for node in child.findall(f".//{{{A_NS}}}t")]
        if any(text in remove_texts for text in texts):
            tree.remove(child)
    return ET.tostring(root, encoding="unicode")


def improve_slide3(xml: str) -> str:
    xml = remove_text_shapes(xml, {"How the web-app will look like"})
    sid = 700
    additions = [
        rect_shape(sid, "Slide 3 top accent", 0, 0, 13.333, 0.18, "3418C9", "3418C9"),
        text_shape(sid + 1, "Slide 3 refined title", 0.45, 0.34, 4.9, 0.36,
                   "How the web app will look", 22, "15122D", True),
        text_shape(sid + 2, "Slide 3 subtitle", 0.47, 0.78, 5.6, 0.22,
                   "A single workspace combines natural-language chat with the dependency graph view.",
                   9, "73728B"),
        rect_shape(sid + 3, "Slide 3 objective panel", 7.05, 0.42, 5.3, 1.05, "F2F0FF", "D7D1FF", "roundRect"),
        text_shape(sid + 4, "Slide 3 objective label", 7.32, 0.66, 1.05, 0.13, "UI GOAL", 8, "3418C9", True),
        text_shape(sid + 5, "Slide 3 objective text", 8.22, 0.62, 3.68, 0.24,
                   "Let users ask graph questions, inspect affected systems, and keep context in one screen.",
                   8, "15122D"),
        rect_shape(sid + 6, "Slide 3 chat label", 0.48, 3.2, 1.3, 0.28, "EAFBF7", "B9EFE2", "roundRect"),
        text_shape(sid + 7, "Slide 3 chat label text", 0.66, 3.295, 0.94, 0.08, "CHAT INPUT", 6, "137C60", True, "ctr"),
        rect_shape(sid + 8, "Slide 3 graph label", 7.18, 1.72, 1.5, 0.28, "EAFBF7", "B9EFE2", "roundRect"),
        text_shape(sid + 9, "Slide 3 graph label text", 7.36, 1.815, 1.13, 0.08, "GRAPH CANVAS", 6, "137C60", True, "ctr"),
        rect_shape(sid + 10, "Slide 3 outcome label", 0.48, 5.84, 1.56, 0.28, "FFF9EA", "F2D492", "roundRect"),
        text_shape(sid + 11, "Slide 3 outcome label text", 0.66, 5.935, 1.2, 0.08, "ANSWER PANEL", 6, "9B6B0B", True, "ctr"),
        line_shape(sid + 12, "Slide 3 flow arrow 1", 6.72, 4.18, 7.0, 4.18, "73728B"),
        rect_shape(sid + 13, "Slide 3 footer panel", 7.08, 6.82, 5.22, 0.38, "15122D", "15122D", "roundRect"),
        text_shape(sid + 14, "Slide 3 footer text", 7.34, 6.955, 4.7, 0.09,
                   "Designed for impact analysis, root-cause checks, and dependency exploration.",
                   7, "FFFFFF", True),
    ]
    return inject(xml, additions)


def improve_slide4(xml: str) -> str:
    xml = remove_text_shapes(xml, {"Sample prompt"})
    sid = 800
    additions = [
        rect_shape(sid, "Slide 4 left panel", 0.38, 0.42, 2.78, 6.42, "15122D", "15122D", "roundRect"),
        text_shape(sid + 1, "Slide 4 title", 0.7, 0.82, 2.12, 0.26, "Sample Prompt", 18, "FFFFFF", True),
        text_shape(sid + 2, "Slide 4 subtitle", 0.72, 1.32, 2.05, 0.32,
                   "The user asks a plain-language operations question instead of writing Cypher.",
                   9, "E8EAF6"),
        text_shape(sid + 3, "Slide 4 step 1", 0.74, 2.1, 2.02, 0.22, "1. Enter the affected system", 10, "46D7E8", True),
        text_shape(sid + 4, "Slide 4 step 1 body", 0.74, 2.46, 2.0, 0.34,
                   "Example: which downstream systems are impacted if payment API is down?",
                   8, "FFFFFF"),
        text_shape(sid + 5, "Slide 4 step 2", 0.74, 3.26, 2.02, 0.22, "2. Agent queries graph", 10, "46D7E8", True),
        text_shape(sid + 6, "Slide 4 step 2 body", 0.74, 3.62, 2.0, 0.34,
                   "Approved tools call backend services and Neo4j, then return dependency paths.",
                   8, "FFFFFF"),
        text_shape(sid + 7, "Slide 4 step 3", 0.74, 4.42, 2.02, 0.22, "3. UI shows evidence", 10, "46D7E8", True),
        text_shape(sid + 8, "Slide 4 step 3 body", 0.74, 4.78, 2.0, 0.34,
                   "The response links the answer to graph highlights and verification metadata.",
                   8, "FFFFFF"),
        rect_shape(sid + 9, "Slide 4 badge", 0.74, 6.0, 1.82, 0.36, "EAFBF7", "B9EFE2", "roundRect"),
        text_shape(sid + 10, "Slide 4 badge text", 0.92, 6.13, 1.45, 0.09, "NO DATABASE ACCESS", 6, "137C60", True, "ctr"),
        rect_shape(sid + 11, "Slide 4 top label", 3.58, 0.28, 2.0, 0.28, "F2F0FF", "D7D1FF", "roundRect"),
        text_shape(sid + 12, "Slide 4 top label text", 3.78, 0.375, 1.6, 0.08, "PROMPT AND RESPONSE", 6, "3418C9", True, "ctr"),
        rect_shape(sid + 13, "Slide 4 lower label", 3.58, 3.78, 1.9, 0.28, "FFF9EA", "F2D492", "roundRect"),
        text_shape(sid + 14, "Slide 4 lower label text", 3.78, 3.875, 1.5, 0.08, "GRAPH EVIDENCE", 6, "9B6B0B", True, "ctr"),
        line_shape(sid + 15, "Slide 4 arrow", 3.16, 3.34, 3.54, 3.34, "46D7E8"),
    ]
    return inject(xml, additions)


def improve_slide5(xml: str) -> str:
    xml = remove_text_shapes(xml, {"What is an ai-agent"})
    sid = 900
    additions = [
        rect_shape(sid, "Slide 5 top accent", 0, 0, 13.333, 0.18, "3418C9", "3418C9"),
        text_shape(sid + 1, "Slide 5 refined title", 0.45, 0.34, 4.7, 0.36,
                   "What is an AI agent?", 22, "15122D", True),
        text_shape(sid + 2, "Slide 5 subtitle", 0.47, 0.78, 5.7, 0.22,
                   "An LLM becomes useful for operations when it can plan, call tools, and verify results.",
                   9, "73728B"),
        rect_shape(sid + 3, "Slide 5 left explanation", 0.62, 1.32, 3.08, 1.12, "F2F0FF", "D7D1FF", "roundRect"),
        text_shape(sid + 4, "Slide 5 llm label", 0.9, 1.6, 0.72, 0.13, "LLM", 10, "3418C9", True),
        text_shape(sid + 5, "Slide 5 llm body", 1.55, 1.5, 1.82, 0.28,
                   "Understands the user question and decides the next reasoning step.",
                   8, "15122D"),
        rect_shape(sid + 6, "Slide 5 right explanation", 8.55, 1.32, 3.48, 1.12, "EAFBF7", "B9EFE2", "roundRect"),
        text_shape(sid + 7, "Slide 5 tools label", 8.84, 1.6, 0.88, 0.13, "TOOLS", 10, "137C60", True),
        text_shape(sid + 8, "Slide 5 tools body", 9.72, 1.5, 1.9, 0.28,
                   "Read-only backend functions fetch graph data safely from Neo4j.",
                   8, "15122D"),
        rect_shape(sid + 9, "Slide 5 comparison", 4.28, 5.58, 4.72, 0.72, "15122D", "15122D", "roundRect"),
        text_shape(sid + 10, "Slide 5 comparison text", 4.58, 5.84, 4.12, 0.12,
                   "AI agent = brain for reasoning + tools for controlled actions",
                   9, "FFFFFF", True, "ctr"),
        rect_shape(sid + 11, "Slide 5 use case", 0.72, 6.62, 11.9, 0.45, "FFF9EA", "F2D492", "roundRect"),
        text_shape(sid + 12, "Slide 5 use case text", 1.02, 6.78, 11.2, 0.11,
                   "In this project, the agent cannot edit Neo4j; it can only call approved tools to answer dependency-impact questions.",
                   8, "5C4514", True),
        line_shape(sid + 13, "Slide 5 left arrow", 3.78, 3.46, 4.5, 3.46, "73728B"),
        line_shape(sid + 14, "Slide 5 right arrow", 8.24, 3.46, 7.52, 3.46, "73728B"),
    ]
    return inject(xml, additions)


def main() -> None:
    if not TARGET_DECK.exists():
        raise FileNotFoundError(TARGET_DECK)

    backup = SOURCE_BACKUP
    if not backup.exists():
        shutil.copyfile(TARGET_DECK, backup)

    temp_deck = TARGET_DECK.with_suffix(".slides-3-5.tmp.pptx")
    with zipfile.ZipFile(backup, "r") as source_zip:
        entries = {entry.filename: source_zip.read(entry.filename) for entry in source_zip.infolist()}

    entries["ppt/slides/slide3.xml"] = improve_slide3(entries["ppt/slides/slide3.xml"].decode("utf-8")).encode("utf-8")
    entries["ppt/slides/slide4.xml"] = improve_slide4(entries["ppt/slides/slide4.xml"].decode("utf-8")).encode("utf-8")
    entries["ppt/slides/slide5.xml"] = improve_slide5(entries["ppt/slides/slide5.xml"].decode("utf-8")).encode("utf-8")

    with zipfile.ZipFile(temp_deck, "w", compression=zipfile.ZIP_DEFLATED) as out_zip:
        for name, data in entries.items():
            out_zip.writestr(name, data)

    temp_deck.replace(TARGET_DECK)
    print(TARGET_DECK)
    print("Updated slides 3, 4, and 5 without resizing existing images")
    print(f"Backup: {backup}")


if __name__ == "__main__":
    main()
