import csv
import io
from typing import Any

from .csv_import_utils import (
    CSV_FIELD_PATTERNS,
    normalize_header,
    normalize_system_type,
    parse_boolean,
    read_first_value,
)
from .graph_service import GraphService
from .system_reference_resolver import SystemReferenceResolver, normalize_identifier


# Parses raw CSV text into normalized headers and row dictionaries.
# This is the first ingestion step: raw CSV becomes structured row data, not
# text chunks for vector search.
class CsvTextParser:
    # Reads CSV text and returns normalized headers plus non-empty rows.
    def parse(self, csv_text: str) -> dict[str, Any]:
        normalized_text = str(csv_text or "").lstrip("\ufeff")
        reader = csv.reader(io.StringIO(normalized_text))
        rows = [row for row in reader if any(str(cell).strip() for cell in row)]
        if not rows:
            return {"headers": [], "rows": []}

        headers = [normalize_header(header) for header in rows[0]]
        parsed_rows = []
        for values in rows[1:]:
            parsed_rows.append(
                {
                    header: (values[index].strip() if index < len(values) else "")
                    for index, header in enumerate(headers)
                }
            )

        return {"headers": headers, "rows": parsed_rows}


# Maps raw CSV rows into dependency import records.
# Header matching is intentionally heuristic so common source/target column
# names can be accepted without requiring one exact CSV format.
class CsvImportRowMapper:
    # Builds and sanitizes a dependency import record from one raw row.
    def map(self, raw_row: dict[str, Any]) -> dict[str, Any]:
        return self.sanitize(self.build_heuristic_record(raw_row))

    # Infers dependency fields from known CSV header patterns.
    def build_heuristic_record(self, row: dict[str, Any]) -> dict[str, Any]:
        source_system_id = read_first_value(row, CSV_FIELD_PATTERNS["sourceSystemId"])
        target_system_id = read_first_value(row, CSV_FIELD_PATTERNS["targetSystemId"])
        source_system_type = read_first_value(row, CSV_FIELD_PATTERNS["sourceSystemType"])
        protocol = read_first_value(row, CSV_FIELD_PATTERNS["protocol"])
        propagate_value = read_first_value(row, CSV_FIELD_PATTERNS["propagate"])
        propagate = parse_boolean(propagate_value)
        issues = []

        if not source_system_id:
            issues.append("Missing source system identifier.")
        if not target_system_id:
            issues.append("Missing target system identifier.")
        if not propagate_value:
            issues.append("Missing propagate value.")
        elif propagate is None:
            issues.append(f'Invalid propagate value "{propagate_value}". Use only true or false.')

        return {
            "action": "upsert" if source_system_id and target_system_id else "skip",
            "sourceSystemId": source_system_id,
            "sourceSystemType": normalize_system_type(source_system_type),
            "targetSystemId": target_system_id,
            "targetSystemType": "",
            "protocol": protocol,
            "propagate": propagate if propagate is not None else True,
            "confidence": 0.65 if not issues else 0.2,
            "issues": issues,
        }

    # Normalizes a mapped import record into the expected backend shape.
    def sanitize(self, record: dict[str, Any]) -> dict[str, Any]:
        confidence = record.get("confidence")
        try:
            confidence_value = float(confidence)
        except (TypeError, ValueError):
            confidence_value = 0

        return {
            "action": "skip" if record.get("action") == "skip" else "upsert",
            "sourceSystemId": str(record.get("sourceSystemId") or "").strip(),
            "sourceSystemType": normalize_system_type(record.get("sourceSystemType")),
            "targetSystemId": str(record.get("targetSystemId") or "").strip(),
            "targetSystemType": normalize_system_type(record.get("targetSystemType")),
            "protocol": str(record.get("protocol") or "AFFECTS").strip() or "AFFECTS",
            "propagate": record.get("propagate") if isinstance(record.get("propagate"), bool) else True,
            "confidence": confidence_value,
            "issues": [str(issue).strip() for issue in record.get("issues", []) if str(issue).strip()],
        }


# Validates raw and mapped CSV import rows before persistence.
class CsvImportRecordValidator:
    # Reports missing or malformed fields in the original CSV row.
    def validate_raw_row(self, raw_row: dict[str, Any]) -> list[str]:
        issues = []
        source_system_id = read_first_value(raw_row, CSV_FIELD_PATTERNS["sourceSystemId"])
        target_system_id = read_first_value(raw_row, CSV_FIELD_PATTERNS["targetSystemId"])
        protocol = read_first_value(raw_row, CSV_FIELD_PATTERNS["protocol"])
        propagate_value = read_first_value(raw_row, CSV_FIELD_PATTERNS["propagate"])

        if not source_system_id:
            issues.append("Missing source system identifier.")
        if not target_system_id:
            issues.append("Missing target system identifier.")
        if not protocol:
            issues.append("Missing protocol.")
        if not propagate_value:
            issues.append("Missing propagate value.")
        elif parse_boolean(propagate_value) is None:
            issues.append(f'Invalid propagate value "{propagate_value}". Use only true or false.')

        return issues

    # Reports issues remaining after a row has been mapped and canonicalized.
    def validate_mapped_record(self, record: dict[str, Any]) -> list[str]:
        issues = list(dict.fromkeys(record.get("issues", [])))
        if record.get("action") == "skip":
            return issues

        if not record.get("sourceSystemId"):
            issues.append("Mapped row is missing sourceSystemId.")
        if not record.get("targetSystemId"):
            issues.append("Mapped row is missing targetSystemId.")
        if not record.get("protocol"):
            issues.append("Mapped row is missing protocol.")
        if record.get("sourceSystemType") and record.get("sourceSystemType") not in ["Internal", "External"]:
            issues.append("sourceSystemType must be Internal or External when provided.")

        return issues


# Builds a corrected CSV document from editable preview rows.
class EditableCsvBuilder:
    # Initializes the object with its dependencies and local state.
    def __init__(self):
        self.headers = [
            "source_system_id",
            "target_system_id",
            "source_system_type",
            "protocol",
            "propagate",
        ]

    # Builds the final serialized representation from accumulated rows.
    def build(self, rows: list[dict[str, Any]]) -> str:
        output = io.StringIO()
        writer = csv.writer(output, lineterminator="\n")
        writer.writerow(self.headers)
        for row in rows:
            mapped = row.get("mapped", {})
            writer.writerow(
                [
                    mapped.get("sourceSystemId", ""),
                    mapped.get("targetSystemId", ""),
                    mapped.get("sourceSystemType", ""),
                    mapped.get("protocol", ""),
                    str(mapped.get("propagate", "")).lower()
                    if isinstance(mapped.get("propagate"), bool)
                    else mapped.get("propagate", ""),
                ]
            )
        return output.getvalue().rstrip("\n")


# Resolves imported system references against known graph system IDs.
# Canonicalization keeps imported relationships attached to stable System
# identifiers, which is more useful for graph traversal than storing aliases.
class SystemReferenceCanonicalizer:
    # Initializes the object with its dependencies and local state.
    def __init__(self, resolver: SystemReferenceResolver | None = None):
        self.resolver = resolver or SystemReferenceResolver()

    # Canonicalizes source and target IDs while preserving validation issues.
    def canonicalize(
        self,
        raw_row: dict[str, Any],
        mapped_record: dict[str, Any],
        filename: str,
    ) -> dict[str, Any]:
        resolved_record = dict(mapped_record)
        issues = list(mapped_record.get("issues", []))
        row_context = f"CSV import row from {filename or 'unknown.csv'}.\nRow data: {raw_row}"

        for field, label in [("sourceSystemId", "Source"), ("targetSystemId", "Target")]:
            self._canonicalize_field(resolved_record, issues, row_context, field, label)

        return {**resolved_record, "issues": issues}

    # Resolves one source or target system reference and records ambiguity.
    def _canonicalize_field(
        self,
        resolved_record: dict[str, Any],
        issues: list[str],
        row_context: str,
        field: str,
        label: str,
    ) -> None:
        if not resolved_record.get(field):
            return

        resolution = self.resolver.resolve(
            f"{row_context}\nResolve the {label.lower()} system reference.",
            resolved_record[field],
        )

        if resolution["status"] == "resolved" and resolution.get("resolvedSystemId"):
            original_system_id = resolved_record[field]
            if normalize_identifier(resolution["resolvedSystemId"]) == normalize_identifier(original_system_id):
                resolved_record[field] = resolution["resolvedSystemId"]
            return

        if resolution["status"] == "ambiguous":
            top_matches = ", ".join(
                candidate["systemId"] for candidate in resolution["candidates"][:3]
            )
            issues.append(f'{label} system "{resolved_record[field]}" is ambiguous. Top matches: {top_matches}.')


# Coordinates CSV parsing, mapping, validation, duplicate detection, and
# persistence. This is the current ingestion pipeline for dependency data.
class CsvImportService:
    # Initializes the object with its dependencies and local state.
    def __init__(
        self,
        graph_service: GraphService | None = None,
        parser: CsvTextParser | None = None,
        row_mapper: CsvImportRowMapper | None = None,
        validator: CsvImportRecordValidator | None = None,
        canonicalizer: SystemReferenceCanonicalizer | None = None,
        editable_csv_builder: EditableCsvBuilder | None = None,
    ):
        self.graph_service = graph_service or GraphService()
        self.parser = parser or CsvTextParser()
        self.row_mapper = row_mapper or CsvImportRowMapper()
        self.validator = validator or CsvImportRecordValidator()
        self.canonicalizer = canonicalizer or SystemReferenceCanonicalizer(
            SystemReferenceResolver(self.graph_service)
        )
        self.editable_csv_builder = editable_csv_builder or EditableCsvBuilder()

    # Previews or applies CSV dependency rows and returns row-level outcomes.
    def import_dependencies(self, payload: dict[str, Any]) -> dict[str, Any]:
        csv_text = str(payload.get("csvText") or "")
        apply = bool(payload.get("apply"))
        filename = str(payload.get("filename") or "").strip()
        parsed = self.parser.parse(csv_text)
        mapped_rows = []

        # Preview and apply use the same mapping/validation path so the user
        # sees the exact rows that would be written before persistence occurs.
        for index, raw_row in enumerate(parsed["rows"]):
            mapped_rows.append(self.map_import_row(raw_row, index, filename))

        self.mark_duplicate_rows(mapped_rows)
        has_validation_errors = any(row["issues"] for row in mapped_rows)
        counts = self.persist_valid_rows(mapped_rows, apply, has_validation_errors)

        return {
            "parsedRowCount": len(parsed["rows"]),
            "importedCount": counts["importedCount"],
            "skippedCount": counts["skippedCount"],
            "hasValidationErrors": has_validation_errors,
            "editableCsv": self.editable_csv_builder.build(mapped_rows),
            "rows": mapped_rows,
        }

    # Converts one parsed CSV row into preview data with mapped fields and issues.
    def map_import_row(self, raw_row: dict[str, Any], index: int, filename: str) -> dict[str, Any]:
        raw_issues = self.validator.validate_raw_row(raw_row)
        heuristic_record = self.row_mapper.map(raw_row)
        initial_mapped = {
            **heuristic_record,
            "issues": [*heuristic_record["issues"], *raw_issues],
        }
        mapped = self.canonicalizer.canonicalize(raw_row, initial_mapped, filename)

        return {
            "rowNumber": index + 2,
            "raw": raw_row,
            "mapped": mapped,
            "issues": self.validator.validate_mapped_record(mapped),
            "persisted": None,
        }

    # Flags duplicate dependency rows within one CSV import batch.
    def mark_duplicate_rows(self, rows: list[dict[str, Any]]) -> None:
        first_row_by_key: dict[tuple[str, str, str, bool], int] = {}

        for row in rows:
            mapped = row.get("mapped") or {}
            if mapped.get("action") != "upsert":
                continue

            key = self.build_duplicate_key(mapped)
            if not key:
                continue

            first_row_number = first_row_by_key.get(key)
            if first_row_number is None:
                first_row_by_key[key] = row["rowNumber"]
                continue

            duplicate_issue = f"Duplicate dependency row. Matches row {first_row_number}."
            self.add_unique_issue(row, duplicate_issue)
            self.add_unique_issue(mapped, duplicate_issue)

    # Builds a normalized key used to detect duplicate dependency rows.
    def build_duplicate_key(self, mapped: dict[str, Any]) -> tuple[str, str, str, bool] | None:
        source_system_id = str(mapped.get("sourceSystemId") or "").strip().lower()
        target_system_id = str(mapped.get("targetSystemId") or "").strip().lower()
        protocol = str(mapped.get("protocol") or "AFFECTS").strip().lower()
        propagate = mapped.get("propagate")

        if not source_system_id or not target_system_id or not protocol or not isinstance(propagate, bool):
            return None

        return (source_system_id, target_system_id, protocol, propagate)

    # Adds a validation issue only if it is not already present.
    def add_unique_issue(self, target: dict[str, Any], issue: str) -> None:
        issues = target.setdefault("issues", [])
        if issue not in issues:
            issues.append(issue)

    # Writes valid mapped rows when apply mode is enabled.
    def persist_valid_rows(
        self,
        rows: list[dict[str, Any]],
        apply: bool,
        has_validation_errors: bool,
    ) -> dict[str, int]:
        # The import is all-or-nothing for validation errors: one bad row keeps
        # the batch in preview/edit mode instead of partially updating Neo4j.
        if not apply or has_validation_errors:
            return {"importedCount": 0, "skippedCount": len(rows)}

        imported_count = 0
        skipped_count = 0
        for row in rows:
            if row["mapped"].get("action") == "upsert":
                row["persisted"] = self.graph_service.upsert_dependency_row(row["mapped"])
                imported_count += 1
            else:
                skipped_count += 1

        return {"importedCount": imported_count, "skippedCount": skipped_count}
