"""Model-free evidence extraction and conservative chunking for uploaded documents."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re
from typing import Any

from .content_quality import EvidenceContentQuality

try:
    from docx import Document
    from docx.table import Table
    from docx.text.paragraph import Paragraph
except ImportError:  # pragma: no cover - reported at use time in incomplete local environments.
    Document = None
    Table = None
    Paragraph = None

try:
    from pypdf import PdfReader
except ImportError:  # pragma: no cover - reported at use time in incomplete local environments.
    PdfReader = None


@dataclass(frozen=True)
class EvidenceChunk:
    """A citeable chunk ready for embedding and storage."""

    text: str
    token_count: int
    metadata: dict[str, Any]


@dataclass(frozen=True)
class EvidenceDocumentSection:
    """A contiguous DOCX section that can become one evidence source."""

    section_id: str
    title: str
    text: str
    metadata: dict[str, Any]


class EvidenceDocumentProcessor:
    """Extract text PDFs and DOCX files without network or model dependencies."""

    def __init__(self, token_target: int = 150, token_overlap: int = 20):
        self.token_target = max(1, int(token_target))
        self.token_overlap = max(0, min(self.token_target - 1, int(token_overlap)))

    def process_document(self, path: Path, filename: str) -> tuple[str, list[EvidenceChunk]]:
        suffix = path.suffix.lower()
        if suffix == ".pdf":
            return self._process_pdf(path, filename)
        if suffix == ".docx":
            return self._process_docx(path, filename)
        raise ValueError(f"Unsupported document type for {filename}.")

    def process_document_sections(self, path: Path, filename: str) -> list[EvidenceDocumentSection]:
        """Return heading-bounded sections for a DOCX; other formats stay single-source."""
        if path.suffix.lower() != ".docx":
            text, chunks = self.process_document(path, filename)
            return [EvidenceDocumentSection("section-1", "Document", text, {
                **self._metadata(filename), "sectionId": "section-1", "chunks": chunks,
            })]
        return self._docx_sections(path, filename)

    def process_selected_sections(self, path: Path, filename: str, section_ids: list[str]) -> tuple[str, list[EvidenceChunk]]:
        """Extract only selected DOCX sections, preserving their source provenance."""
        sections = self.process_document_sections(path, filename)
        selected = [section for section in sections if section.section_id in set(section_ids)]
        if not selected:
            raise ValueError(f"The selected sections were not found in {filename}.")
        text = "\n\n".join(section.text for section in selected)
        chunks: list[EvidenceChunk] = []
        for section in selected:
            chunks.extend(self._conservative_chunks(text=section.text, filename=filename, metadata=section.metadata))
        return self._require_content(text, chunks, filename)

    def process_text(self, text: str, filename: str) -> list[EvidenceChunk]:
        profile = self._profile_from_text(filename, text)
        return [self._profile_chunk(filename, profile), *self._conservative_chunks(text, filename, self._metadata(filename))]

    def _process_pdf(self, path: Path, filename: str) -> tuple[str, list[EvidenceChunk]]:
        if PdfReader is None:
            raise ValueError("PDF extraction support is not installed in the backend image.")
        try:
            reader = PdfReader(path)
        except Exception as error:
            raise ValueError(f"Could not read PDF {filename}: {error}") from error

        page_texts: list[str] = []
        chunks: list[EvidenceChunk] = []
        for page_number, page in enumerate(reader.pages, start=1):
            try:
                text = str(page.extract_text() or "").strip()
            except Exception as error:
                raise ValueError(f"Could not extract page {page_number} from {filename}: {error}") from error
            if not text:
                continue
            page_texts.append(text)
            chunks.extend(self._conservative_chunks(text, filename, self._metadata(
                filename,
                page_numbers=[page_number],
                provenance=[{"page": page_number}],
            )))

        text = "\n\n".join(page_texts)
        profile = self._profile_from_pdf(filename, reader, text)
        return self._require_content(text, [self._profile_chunk(filename, profile), *chunks], filename)

    def _process_docx(self, path: Path, filename: str) -> tuple[str, list[EvidenceChunk]]:
        sections = self._docx_sections(path, filename)
        text = "\n\n".join(section.text for section in sections)
        chunks: list[EvidenceChunk] = []
        for section in sections:
            chunks.extend(self._conservative_chunks(section.text, filename, section.metadata))
        return self._require_content(text, [self._profile_chunk(filename, self._profile_from_docx(path, filename, text)), *chunks], filename)

    def _profile_from_docx(self, path: Path, filename: str, text: str) -> dict[str, Any]:
        """Extract only explicit DOCX properties and labelled document facts."""
        if Document is None:
            raise ValueError("DOCX extraction support is not installed in the backend image.")
        document = Document(path)
        profile = self._profile_from_text(filename, text)
        heading_match = re.search(r"(?m)^#+\s+(.+?)\s*$", text)
        if heading_match:
            profile["fields"]["title"] = " ".join(heading_match.group(1).split())
            profile["provenance"]["title"] = "document heading"
        properties = document.core_properties
        for field, value in {
            "title": properties.title,
            "author": properties.author,
            "subject": properties.subject,
        }.items():
            normalized = " ".join(str(value or "").split())
            if normalized:
                profile["fields"].setdefault(field, normalized)
                profile["provenance"].setdefault(field, "DOCX core property")
        return profile

    def _profile_from_pdf(self, filename: str, reader: Any, text: str) -> dict[str, Any]:
        """Extract explicit PDF document information without inferring ownership."""
        profile = self._profile_from_text(filename, text)
        metadata = getattr(reader, "metadata", None) or {}
        for field, keys in {
            "title": ("/Title", "title"),
            "author": ("/Author", "author"),
            "subject": ("/Subject", "subject"),
        }.items():
            value = next((metadata.get(key) for key in keys if metadata.get(key)), "")
            normalized = " ".join(str(value or "").split())
            if normalized:
                profile["fields"].setdefault(field, normalized)
                profile["provenance"].setdefault(field, "PDF document property")
        return profile

    def _profile_from_text(self, filename: str, text: str) -> dict[str, Any]:
        """Capture labelled owner-like facts without treating unlabelled prose as metadata."""
        fields = {"title": Path(filename).stem or filename}
        provenance = {"title": "uploaded filename"}
        aliases = {
            "document owner": "owner",
            "owner": "owner",
            "prepared by": "preparer",
            "preparer": "preparer",
            "author": "author",
            "version": "version",
            "effective date": "effectiveDate",
        }
        pattern = re.compile(
            r"^\s*(document owner|owner|prepared by|preparer|author|version|effective date)\s*(?::|\|)\s*(.+?)\s*$",
            re.IGNORECASE,
        )
        for line in str(text or "").splitlines()[:80]:
            match = pattern.match(line)
            if not match:
                continue
            field = aliases[match.group(1).lower()]
            value = " ".join(match.group(2).split())
            if value and field not in fields:
                fields[field] = value
                provenance[field] = "labelled document content"
        return {"fields": fields, "provenance": provenance}

    def _profile_chunk(self, filename: str, profile: dict[str, Any]) -> EvidenceChunk:
        """Create a small citeable chunk so profile facts use the normal retrieval path."""
        fields = profile.get("fields") if isinstance(profile.get("fields"), dict) else {}
        lines = ["Document profile"]
        labels = {
            "title": "Title",
            "owner": "Owner",
            "preparer": "Prepared by",
            "author": "Author",
            "version": "Version",
            "effectiveDate": "Effective date",
            "subject": "Subject",
        }
        for field, label in labels.items():
            value = " ".join(str(fields.get(field) or "").split())
            if value:
                lines.append(f"{label}: {value}")
        text = "\n".join(lines)
        return EvidenceChunk(
            text=text,
            token_count=self._approximate_token_count(text),
            metadata={
                **self._metadata(filename),
                "chunkType": "document_profile",
                "documentProfile": fields,
                "profileProvenance": profile.get("provenance") or {},
            },
        )

    def _docx_sections(self, path: Path, filename: str) -> list[EvidenceDocumentSection]:
        if Document is None:
            raise ValueError("DOCX extraction support is not installed in the backend image.")
        try:
            document = Document(path)
        except Exception as error:
            raise ValueError(f"Could not read DOCX {filename}: {error}") from error

        sections: list[dict[str, Any]] = []
        current: dict[str, Any] | None = None
        headings: list[str] = []
        paragraph_number = 0
        table_number = 0
        for block in self._document_blocks(document):
            if Paragraph is not None and isinstance(block, Paragraph):
                paragraph_number += 1
                text = str(block.text or "").strip()
                if not text:
                    continue
                heading_level = self._heading_level(getattr(block.style, "name", ""))
                if heading_level:
                    headings = headings[:heading_level - 1] + [text]
                    current = {
                        "title": text,
                        "headings": list(headings),
                        "parts": ["#" * heading_level + " " + text],
                        "provenance": [{"paragraph": paragraph_number}],
                    }
                    sections.append(current)
                    continue
                if current is None:
                    current = {"title": "Document introduction", "headings": [], "parts": [], "provenance": []}
                    sections.append(current)
                current["parts"].append(text)
                current["provenance"].append({"paragraph": paragraph_number})
                continue

            if Table is not None and isinstance(block, Table):
                table_number += 1
                rows = [" | ".join(" ".join(cell.text.split()) for cell in row.cells).strip() for row in block.rows]
                rows = [row for row in rows if row]
                if not rows:
                    continue
                if current is None:
                    current = {"title": "Document tables", "headings": [], "parts": [], "provenance": []}
                    sections.append(current)
                current["parts"].append(f"Table {table_number}:\n" + "\n".join(rows))
                current["provenance"].append({"table": table_number})

        result = []
        for index, section in enumerate(sections, start=1):
            text = "\n".join(section["parts"]).strip()
            if not text:
                continue
            section_id = f"section-{index}"
            table_numbers = [item["table"] for item in section["provenance"] if "table" in item]
            result.append(EvidenceDocumentSection(section_id, section["title"], text, self._metadata(
                filename,
                headings=section["headings"],
                provenance=section["provenance"],
                table_numbers=table_numbers,
            ) | {"sectionId": section_id}))
        if not result:
            raise ValueError(f"No extractable text was found in {filename}. Scanned PDFs and image-only documents are not supported.")
        return result

    def _document_blocks(self, document: Any):
        """Yield paragraphs and tables in the order they appear in a DOCX body."""
        if Paragraph is None or Table is None:
            return []
        for child in document.element.body.iterchildren():
            if child.tag.endswith("}p"):
                yield Paragraph(child, document)
            elif child.tag.endswith("}tbl"):
                yield Table(child, document)

    def _require_content(self, text: str, chunks: list[EvidenceChunk], filename: str) -> tuple[str, list[EvidenceChunk]]:
        if not text.strip() or not chunks:
            raise ValueError(
                f"No extractable text was found in {filename}. Scanned PDFs and image-only documents are not supported."
            )
        return text, chunks

    def _heading_level(self, style_name: str) -> int | None:
        normalized = str(style_name or "").strip().lower()
        if not normalized.startswith("heading"):
            return None
        suffix = normalized.removeprefix("heading").strip()
        try:
            return max(1, int(suffix))
        except ValueError:
            return 1

    def _metadata(
        self,
        filename: str,
        *,
        page_numbers: list[int] | None = None,
        headings: list[str] | None = None,
        provenance: list[dict[str, Any]] | None = None,
        table_numbers: list[int] | None = None,
    ) -> dict[str, Any]:
        metadata = {
            "filename": filename,
            "pageNumbers": page_numbers or [],
            "headings": headings or [],
            "provenance": provenance or [],
            "tokenCountApproximate": True,
            "chunkingTokenizer": "conservative-character-estimate",
        }
        if table_numbers:
            metadata["tableNumbers"] = table_numbers
        return metadata

    def _conservative_chunks(self, text: str, filename: str, metadata: dict[str, Any]) -> list[EvidenceChunk]:
        """Bound chunks conservatively without a local tokenizer or model download."""
        if EvidenceContentQuality.is_structural_only(text, metadata):
            return []
        normalized = " ".join(str(text or "").split())
        if not normalized:
            return []
        target_chars = self.token_target * 3
        overlap_chars = self.token_overlap * 3
        chunks: list[EvidenceChunk] = []
        start = 0
        while start < len(normalized):
            end = min(len(normalized), start + target_chars)
            if end < len(normalized):
                # Prefer a complete sentence when it occupies at least half of
                # the available budget. Oversized sentences still split on words.
                sentences = list(re.finditer(r"[.!?][\"')\]]*\s+", normalized[start:end + 1]))
                boundary = start + sentences[-1].end() if sentences else 0
                if boundary - start >= target_chars // 2:
                    end = min(boundary, end)
                else:
                    boundary = normalized.rfind(" ", start, end + 1)
                    if boundary > start:
                        end = boundary
            text_chunk = normalized[start:end].strip()
            if text_chunk:
                chunks.append(EvidenceChunk(text_chunk, self._approximate_token_count(text_chunk), {
                    **metadata,
                    "filename": filename,
                }))
            if end >= len(normalized):
                break
            next_start = max(start + 1, end - overlap_chars)
            # An overlap is context, not permission to start in the middle of a
            # word (for example "rvice was restored"). Retain the whole word.
            if next_start < end and next_start > 0 and not normalized[next_start - 1].isspace():
                word_start = normalized.rfind(" ", start, next_start) + 1
                if word_start > start:
                    next_start = word_start
                else:
                    word_end = normalized.find(" ", next_start, end + 1)
                    next_start = word_end + 1 if word_end >= 0 else end
            start = next_start
        return chunks

    def _is_structural_only(self, text: str) -> bool:
        """Keep headings as provenance rather than indexing them as answer evidence."""
        return EvidenceContentQuality.is_structural_only(text)

    def _approximate_token_count(self, text: str) -> int:
        return max(1, (len(str(text or "")) + 2) // 3)
