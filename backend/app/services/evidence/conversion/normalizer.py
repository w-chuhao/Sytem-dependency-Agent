"""Map Docling reading order and table cells to citeable application chunks."""

from dataclasses import asdict
from pathlib import Path
from typing import Any

from ..document_processor import EvidenceDocumentProcessor
from ..content_quality import EvidenceContentQuality


class DoclingNormalizer:
    VERSION = 2

    def __init__(self, processor: EvidenceDocumentProcessor):
        self.processor = processor

    def normalize(self, document: dict[str, Any], filename: str) -> dict[str, Any]:
        items = {item["self_ref"]: item for group in ("texts", "tables", "pictures", "groups")
                 for item in document.get(group, []) if isinstance(item, dict) and "self_ref" in item}
        visited: set[str] = set()

        def walk(node):
            reference = node.get("$ref")
            if reference:
                if reference in visited:
                    return
                visited.add(reference)
                if reference not in items:
                    raise ValueError("Document conversion contains an unresolved content reference.")
                node = items[reference]
            yield node
            for child in node.get("children", []):
                yield from walk(child)

        sections: list[dict[str, Any]] = []
        chunks: list[dict[str, Any]] = []
        headings: list[str] = []
        table_number = 0
        suffix = Path(filename).suffix.lower()
        pending_parts: list[str] = []
        pending_metadata: dict[str, Any] = {}
        report_level: int | None = None

        def emit(parts: list[str], metadata: dict[str, Any]):
            body = "\n\n".join(parts)
            if EvidenceContentQuality.is_structural_only(body) or EvidenceContentQuality.is_context_only(body):
                return
            prefix = EvidenceContentQuality.heading_prefix(metadata["headings"])
            content = f"{prefix}\n{body}" if prefix else body
            for chunk in self.processor._conservative_chunks(content, filename, {
                **metadata, "headingPrefix": prefix, "chunkingVersion": self.VERSION,
            }):
                chunks.append(asdict(chunk))

        def flush():
            if pending_parts:
                emit(pending_parts, pending_metadata)
                pending_parts.clear()
                pending_metadata.clear()

        def append_prose(part: str, metadata: dict[str, Any]):
            # Never borrow evidence from another section, PDF page, or slide.
            boundary = ("sectionId", "pageNumbers", "slideNumbers")
            if pending_parts and any(pending_metadata[key] != metadata[key] for key in boundary):
                flush()
            prefix = EvidenceContentQuality.heading_prefix(metadata["headings"])
            budget = self.processor.token_target * 3 - len(prefix) - 1
            combined = " ".join([*pending_parts, part])
            # Keep isolated dates/field labels with the following fact even when
            # that makes a long paragraph pass through the bounded splitter.
            context_only = EvidenceContentQuality.is_context_only(" ".join(pending_parts))
            if pending_parts and len(combined) > budget and not context_only:
                flush()
            if not pending_parts:
                pending_metadata.update({**metadata, "provenance": list(metadata["provenance"])})
            else:
                for origin in metadata["provenance"]:
                    if origin not in pending_metadata["provenance"]:
                        pending_metadata["provenance"].append(origin)
            pending_parts.append(part)

        for item in walk(document.get("body") or {}):
            label = item.get("label", "")
            text = str(item.get("text") or "").strip()
            if label in {"page_header", "page_footer"}:
                continue
            if not text and label != "table":
                continue
            inferred_heading = label == "text" and EvidenceContentQuality.is_section_title(text)
            is_heading = label in {"section_header", "title"} or inferred_heading
            if is_heading and text:
                flush()
                if inferred_heading:
                    if text.casefold().strip() in {"past incident report", "incident report"}:
                        level = len(headings) + 1
                        report_level = level
                    else:
                        level = report_level + 1 if report_level else max(1, len(headings))
                else:
                    level = max(1, int(item.get("level") or 1))
                    if report_level is not None and level <= report_level:
                        report_level = None
                headings = headings[:level - 1] + [text]
                sections.append(self._section(len(sections) + 1, text, headings))
            if not sections:
                sections.append(self._section(1, "Document introduction", []))
            section = sections[-1]
            provenance = item.get("prov") or []
            numbers = sorted({int(p["page_no"]) for p in provenance if p.get("page_no") is not None})
            metadata = {
                "filename": filename, "sectionId": section["sectionId"], "headings": list(headings),
                "pageNumbers": numbers if suffix == ".pdf" else [],
                "slideNumbers": numbers if suffix == ".pptx" else [],
                "provenance": [{"elementRef": item.get("self_ref"), **p} for p in provenance] or [{"elementRef": item.get("self_ref")}],
                "conversionEngine": "docling",
            }
            if label == "table":
                table_number += 1
                metadata["tableNumbers"] = [table_number]
                parts = self._table_rows(item.get("data") or {}, table_number)
            elif text:
                parts = [text]
            else:
                continue
            section["metadata"]["provenance"].extend(metadata["provenance"])
            section["parts"].extend(parts)
            if is_heading:
                continue
            if label == "table":
                flush()
                # Table rows remain independent facts with their column labels.
                for part in parts:
                    emit([part], metadata)
            else:
                for part in parts:
                    append_prose(part, metadata)
        flush()
        result_sections = []
        for section in sections:
            text = "\n\n".join(section.pop("parts"))
            if text.strip():
                result_sections.append({**section, "text": text})
        text = "\n\n".join(section["text"] for section in result_sections)
        if not text.strip() or not chunks:
            raise ValueError("No usable document content was extracted. Check the scan quality or file contents.")
        profile = self.processor._profile_chunk(filename, self.processor._profile_from_text(filename, text))
        return {"text": text, "chunks": [asdict(profile), *chunks], "sections": result_sections,
                "conversion": {"engine": "docling", "documentSchema": document.get("version", ""),
                               **document.get("_conversion", {}), "normalizerVersion": self.VERSION}}

    @staticmethod
    def _section(index: int, title: str, headings: list[str]) -> dict[str, Any]:
        return {"sectionId": f"section-{index}", "title": title, "parts": [],
                "metadata": {"headings": list(headings), "provenance": []}}

    @staticmethod
    def _table_rows(data: dict[str, Any], table_number: int) -> list[str]:
        cells = data.get("table_cells") or []
        rows: dict[int, dict[int, str]] = {}
        headers: dict[int, str] = {}
        for cell in cells:
            value = " ".join(str(cell.get("text") or "").split())
            start = int(cell.get("start_col_offset_idx", 0))
            end = int(cell.get("end_col_offset_idx", start + 1))
            row_start = int(cell.get("start_row_offset_idx", 0))
            row_end = int(cell.get("end_row_offset_idx", row_start + 1))
            for column in range(start, end):
                if cell.get("column_header"):
                    headers[column] = " / ".join(filter(None, [headers.get(column), value]))
                else:
                    for row in range(row_start, row_end):
                        rows.setdefault(row, {})[column] = value
        return [f"Table {table_number}, row {row + 1}: " + "; ".join(
            f"{headers.get(col, f'Column {col + 1}')}: {value}" for col, value in sorted(values.items())
        ) for row, values in sorted(rows.items()) if any(values.values())]
