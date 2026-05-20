from __future__ import annotations

import shutil
import zipfile
from pathlib import Path

from create_ai_architecture_slide import inches, rect_shape, text_shape
from create_ai_architecture_deck import slide_xml


ROOT = Path(__file__).resolve().parents[3]
TARGET_DECK = ROOT / "system dependency presentation.pptx"
LAST_SLIDE = "ppt/slides/slide7.xml"


def workflow_slide() -> str:
    content: list[str] = []
    sid = 2
    content.extend([
        rect_shape(sid, "Top accent", 0, 0, 13.333, 0.18, "3418C9", "3418C9"),
        text_shape(sid + 1, "Title", 0.45, 0.34, 9.7, 0.42,
                   "Prompt Processing Flow", 22, "15122D", True),
        text_shape(sid + 2, "Subtitle", 0.47, 0.79, 9.8, 0.26,
                   "What happens after the user submits a graph question.",
                   10, "73728B"),
        rect_shape(sid + 3, "Badge", 10.55, 0.37, 2.32, 0.42, "EAFBF7", "B9EFE2", "roundRect"),
        text_shape(sid + 4, "Badge text", 10.73, 0.49, 1.96, 0.14,
                   "Runtime workflow", 8, "137C60", True, "ctr"),
    ])
    sid += 5

    steps = [
        ("1", "01 Prompt enters", "Frontend sends the chat question and recent history to the backend API.", "014E63"),
        ("2", "02 Agent chooses", "The orchestrator builds a prompt and Gemini selects from approved read-only graph tools.", "045B72"),
        ("3", "03 Graph services", "Backend services resolve systems and fetch nodes, relationships, protocols, and traversal results.", "05657C"),
        ("4", "04 Tool trace", "The agent drafts an answer using only returned tool data and records the trace.", "0A5268"),
        ("5", "05 Verifier checks", "A second model compares the draft against graph data and can revise unsupported statements.", "163B4C"),
        ("6", "06 Frontend renders", "The answer, verification metadata, and graph highlight action return to the UI.", "102F40"),
    ]
    x_positions = [0.72, 2.78, 4.84, 6.9, 8.96, 11.02]
    for index, ((num, title, desc, color), x) in enumerate(zip(steps, x_positions)):
        content.extend([
            chevron_shape(sid, f"Step {num} chevron", x, 1.88, 1.82, 0.55, color),
            text_shape(sid + 1, f"Step {num} number", x + 0.8, 2.07, 0.22, 0.12, num, 12, "FFFFFF", True, "ctr"),
            text_shape(sid + 2, f"Step {num} title", x + 0.02, 2.92, 1.58, 0.36, title, 13, "15122D", True),
            text_shape(sid + 3, f"Step {num} desc", x + 0.02, 3.57, 1.55, 1.25, desc, 11, "313044"),
        ])
        sid += 4

    content.extend([
        rect_shape(sid, "Query callout", 0.72, 5.68, 5.45, 0.66, "EAFBF7", "B9EFE2", "roundRect"),
        text_shape(sid + 1, "Query callout text", 0.96, 5.89, 4.95, 0.16,
                   "Example queries: downstream impact, internal system list, probable root cause.",
                   8, "137C60", True),
        rect_shape(sid + 2, "Future callout", 6.46, 5.68, 5.9, 0.66, "F2F0FF", "D7D1FF", "roundRect"),
        text_shape(sid + 3, "Future callout text", 6.72, 5.89, 5.35, 0.16,
                   "Future: connect system logs to predict whether a system may go down.",
                   8, "3418C9", True),
        rect_shape(sid + 4, "Safety strip", 0.72, 6.64, 11.64, 0.46, "FFF9EA", "F2D492", "roundRect"),
        text_shape(sid + 5, "Safety strip text", 1.02, 6.8, 11.05, 0.12,
                   "Safety boundary: chatbot requests cannot directly write to Neo4j; all graph access goes through backend-owned tools and services.",
                   8, "5C4514", True),
    ])
    return slide_xml("\n".join(content))


def chevron_shape(shape_id: int, name: str, x: float, y: float, w: float, h: float, fill: str) -> str:
    return f"""
      <p:sp>
        <p:nvSpPr><p:cNvPr id="{shape_id}" name="{name}"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>
        <p:spPr>
          <a:xfrm><a:off x="{inches(x)}" y="{inches(y)}"/><a:ext cx="{inches(w)}" cy="{inches(h)}"/></a:xfrm>
          <a:prstGeom prst="chevron"><a:avLst/></a:prstGeom>
          <a:solidFill><a:srgbClr val="{fill}"/></a:solidFill>
          <a:ln><a:noFill/></a:ln>
        </p:spPr>
        <p:txBody><a:bodyPr/><a:lstStyle/><a:p/></p:txBody>
      </p:sp>"""


def main() -> None:
    if not TARGET_DECK.exists():
        raise FileNotFoundError(TARGET_DECK)

    backup = TARGET_DECK.with_suffix(".before-workflow-slide.pptx")
    if not backup.exists():
        shutil.copyfile(TARGET_DECK, backup)

    temp_deck = TARGET_DECK.with_suffix(".workflow.tmp.pptx")
    with zipfile.ZipFile(TARGET_DECK, "r") as source_zip:
        entries = {entry.filename: source_zip.read(entry.filename) for entry in source_zip.infolist()}

    entries[LAST_SLIDE] = workflow_slide().strip().encode("utf-8")

    with zipfile.ZipFile(temp_deck, "w", compression=zipfile.ZIP_DEFLATED) as out_zip:
        for name, data in entries.items():
            out_zip.writestr(name, data)

    temp_deck.replace(TARGET_DECK)
    print(TARGET_DECK)
    print(f"Updated {LAST_SLIDE}")
    print(f"Backup: {backup}")


if __name__ == "__main__":
    main()
