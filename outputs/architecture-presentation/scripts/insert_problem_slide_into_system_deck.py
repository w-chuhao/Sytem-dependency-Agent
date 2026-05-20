from __future__ import annotations

import re
import shutil
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET


ROOT = Path(__file__).resolve().parents[3]
SOURCE_DECK = ROOT / "outputs" / "architecture-presentation" / "ai-agent-architecture-deck.pptx"
TARGET_DECK = ROOT / "system dependency presentation.pptx"

CONTENT_TYPES_NS = "http://schemas.openxmlformats.org/package/2006/content-types"
REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"
P_NS = "http://schemas.openxmlformats.org/presentationml/2006/main"
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
EP_NS = "http://schemas.openxmlformats.org/officeDocument/2006/extended-properties"

ET.register_namespace("", CONTENT_TYPES_NS)
ET.register_namespace("p", P_NS)
ET.register_namespace("r", R_NS)


def read_entry(zf: zipfile.ZipFile, name: str) -> bytes:
    with zf.open(name) as handle:
        return handle.read()


def next_slide_name(existing_names: list[str]) -> str:
    numbers = []
    for name in existing_names:
        match = re.fullmatch(r"ppt/slides/slide(\d+)\.xml", name)
        if match:
            numbers.append(int(match.group(1)))
    return f"ppt/slides/slide{max(numbers, default=0) + 1}.xml"


def next_rel_id(root: ET.Element) -> str:
    ids = []
    for relationship in root.findall(f"{{{REL_NS}}}Relationship"):
        rel_id = relationship.attrib.get("Id", "")
        match = re.fullmatch(r"rId(\d+)", rel_id)
        if match:
            ids.append(int(match.group(1)))
    return f"rId{max(ids, default=0) + 1}"


def update_content_types(xml_bytes: bytes, slide_name: str) -> bytes:
    root = ET.fromstring(xml_bytes)
    part_name = "/" + slide_name
    exists = any(
        child.tag == f"{{{CONTENT_TYPES_NS}}}Override" and child.attrib.get("PartName") == part_name
        for child in root
    )
    if not exists:
        ET.SubElement(
            root,
            f"{{{CONTENT_TYPES_NS}}}Override",
            {
                "PartName": part_name,
                "ContentType": "application/vnd.openxmlformats-officedocument.presentationml.slide+xml",
            },
        )
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def update_presentation_rels(xml_bytes: bytes, slide_name: str, rel_id: str) -> bytes:
    root = ET.fromstring(xml_bytes)
    ET.SubElement(
        root,
        f"{{{REL_NS}}}Relationship",
        {
            "Id": rel_id,
            "Type": "http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide",
            "Target": slide_name.replace("ppt/", ""),
        },
    )
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def update_presentation(xml_bytes: bytes, rel_id: str) -> bytes:
    root = ET.fromstring(xml_bytes)
    slide_id_list = root.find(f"{{{P_NS}}}sldIdLst")
    if slide_id_list is None:
        raise ValueError("presentation.xml does not contain p:sldIdLst")

    current_ids = [int(child.attrib["id"]) for child in slide_id_list if "id" in child.attrib]
    new_id = str(max(current_ids, default=255) + 1)
    new_slide_id = ET.Element(f"{{{P_NS}}}sldId", {"id": new_id, f"{{{R_NS}}}id": rel_id})
    slide_id_list.insert(0, new_slide_id)
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def update_app_props(xml_bytes: bytes, slide_count: int) -> bytes:
    root = ET.fromstring(xml_bytes)
    slides = root.find(f"{{{EP_NS}}}Slides")
    if slides is not None:
        slides.text = str(slide_count)
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def main() -> None:
    if not SOURCE_DECK.exists():
        raise FileNotFoundError(SOURCE_DECK)
    if not TARGET_DECK.exists():
        raise FileNotFoundError(TARGET_DECK)

    backup = TARGET_DECK.with_suffix(".before-problem-slide.pptx")
    if not backup.exists():
        shutil.copyfile(TARGET_DECK, backup)

    with zipfile.ZipFile(SOURCE_DECK, "r") as source_zip:
        problem_slide = read_entry(source_zip, "ppt/slides/slide1.xml")
        problem_rels = read_entry(source_zip, "ppt/slides/_rels/slide1.xml.rels")

    temp_deck = TARGET_DECK.with_suffix(".tmp.pptx")
    with zipfile.ZipFile(TARGET_DECK, "r") as target_zip:
        entries = {entry.filename: read_entry(target_zip, entry.filename) for entry in target_zip.infolist()}

    slide_names = [name for name in entries if re.fullmatch(r"ppt/slides/slide\d+\.xml", name)]
    new_slide_name = next_slide_name(slide_names)
    new_slide_rels = f"ppt/slides/_rels/{Path(new_slide_name).name}.rels"

    rels_root = ET.fromstring(entries["ppt/_rels/presentation.xml.rels"])
    new_rel_id = next_rel_id(rels_root)
    new_slide_count = len(slide_names) + 1

    entries["[Content_Types].xml"] = update_content_types(entries["[Content_Types].xml"], new_slide_name)
    entries["ppt/_rels/presentation.xml.rels"] = update_presentation_rels(
        entries["ppt/_rels/presentation.xml.rels"], new_slide_name, new_rel_id
    )
    entries["ppt/presentation.xml"] = update_presentation(entries["ppt/presentation.xml"], new_rel_id)
    entries["docProps/app.xml"] = update_app_props(entries["docProps/app.xml"], new_slide_count)
    entries[new_slide_name] = problem_slide
    entries[new_slide_rels] = problem_rels

    with zipfile.ZipFile(temp_deck, "w", compression=zipfile.ZIP_DEFLATED) as out_zip:
        for name, data in entries.items():
            out_zip.writestr(name, data)

    temp_deck.replace(TARGET_DECK)
    print(TARGET_DECK)
    print(f"Inserted {new_slide_name} as first slide")
    print(f"Backup: {backup}")


if __name__ == "__main__":
    main()
