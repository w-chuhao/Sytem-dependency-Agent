"""Service-layer logic for csv import service."""

import csv
import io
from typing import Any

from .csv_import_fields import (
    CSV_FIELD_PATTERNS,
    normalize_header,
    normalize_tier,
    normalize_system_type,
    normalize_token,
    parse_boolean,
    read_first_value,
)
from ..graph import GraphService, SystemReferenceResolver, normalize_identifier

IMPORT_HEADERS = [
    "source_system_id",
    "source_display_name",
    "source_system_type",
    "source_tier",
    "source_component_kind",
    "source_owner_domain",
    "target_system_id",
    "protocol",
    "interaction_type",
    "impact",
    "propagate",
    "reason",
]

ALLOWED_TIERS = {"web", "app", "database", "queue", "external", "customer"}
ALLOWED_IMPACTS = {"critical", "degraded", "non_blocking", "informational"}


# Parses raw CSV text into normalized headers and row dictionaries.
# This is the first ingestion step: raw CSV becomes structured row data, not
# text chunks for vector search.
class CsvTextParser:
    # Reads CSV text and returns normalized headers plus non-empty rows.
    """Encapsulates csv text parser behavior."""
    def parse(self, csv_text: str) -> dict[str, Any]:
        """Perform parse."""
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
    """Encapsulates csv import row mapper behavior."""
    def map(self, raw_row: dict[str, Any]) -> dict[str, Any]:
        """Perform map."""
        return self.sanitize(self.build_heuristic_record(raw_row))

    # Infers dependency fields from known CSV header patterns.
    def build_heuristic_record(self, row: dict[str, Any]) -> dict[str, Any]:
        """Build heuristic record."""
        record = {
            "sourceSystemId": read_first_value(row, CSV_FIELD_PATTERNS["sourceSystemId"]),
            "sourceDisplayName": read_first_value(row, CSV_FIELD_PATTERNS["sourceDisplayName"]),
            "sourceSystemType": read_first_value(row, CSV_FIELD_PATTERNS["sourceSystemType"]),
            "sourceTier": read_first_value(row, CSV_FIELD_PATTERNS["sourceTier"]),
            "sourceComponentKind": read_first_value(row, CSV_FIELD_PATTERNS["sourceComponentKind"]),
            "sourceOwnerDomain": read_first_value(row, CSV_FIELD_PATTERNS["sourceOwnerDomain"]),
            "targetSystemId": read_first_value(row, CSV_FIELD_PATTERNS["targetSystemId"]),
            "targetDisplayName": read_first_value(row, CSV_FIELD_PATTERNS["targetDisplayName"]),
            "targetSystemType": read_first_value(row, CSV_FIELD_PATTERNS["targetSystemType"]),
            "targetTier": read_first_value(row, CSV_FIELD_PATTERNS["targetTier"]),
            "targetComponentKind": read_first_value(row, CSV_FIELD_PATTERNS["targetComponentKind"]),
            "targetOwnerDomain": read_first_value(row, CSV_FIELD_PATTERNS["targetOwnerDomain"]),
            "protocol": read_first_value(row, CSV_FIELD_PATTERNS["protocol"]),
            "interactionType": read_first_value(row, CSV_FIELD_PATTERNS["interactionType"]),
            "impact": read_first_value(row, CSV_FIELD_PATTERNS["impact"]),
            "reason": read_first_value(row, CSV_FIELD_PATTERNS["reason"]),
        }
        propagate_value = read_first_value(row, CSV_FIELD_PATTERNS["propagate"])
        propagate = parse_boolean(propagate_value)
        issues = []
        has_target = bool(record["targetSystemId"])

        if not record["sourceSystemId"]:
            issues.append("Missing source system identifier.")
        if has_target and not propagate_value:
            issues.append("Missing propagate value.")
        elif has_target and propagate is None:
            issues.append(f'Invalid propagate value "{propagate_value}". Use only true or false.')

        return {
            **record,
            "action": "upsert" if record["sourceSystemId"] else "skip",
            "propagate": propagate if propagate is not None else True,
            "confidence": 0.65 if not issues else 0.2,
            "issues": issues,
        }

    # Normalizes a mapped import record into the expected backend shape.
    def sanitize(self, record: dict[str, Any]) -> dict[str, Any]:
        """Perform sanitize."""
        confidence = record.get("confidence")
        try:
            confidence_value = float(confidence)
        except (TypeError, ValueError):
            confidence_value = 0

        return {
            "action": "skip" if record.get("action") == "skip" else "upsert",
            "sourceSystemId": str(record.get("sourceSystemId") or "").strip(),
            "sourceDisplayName": str(record.get("sourceDisplayName") or "").strip(),
            "sourceSystemType": normalize_system_type(record.get("sourceSystemType")),
            "sourceTier": normalize_tier(record.get("sourceTier")),
            "sourceComponentKind": normalize_token(record.get("sourceComponentKind")),
            "sourceOwnerDomain": normalize_token(record.get("sourceOwnerDomain")),
            "targetSystemId": str(record.get("targetSystemId") or "").strip(),
            "targetDisplayName": str(record.get("targetDisplayName") or "").strip(),
            "targetSystemType": normalize_system_type(record.get("targetSystemType")),
            "targetTier": normalize_tier(record.get("targetTier")),
            "targetComponentKind": normalize_token(record.get("targetComponentKind")),
            "targetOwnerDomain": normalize_token(record.get("targetOwnerDomain")),
            "protocol": str(record.get("protocol") or "").strip(),
            "interactionType": normalize_token(record.get("interactionType")),
            "impact": normalize_token(record.get("impact")),
            "propagate": record.get("propagate") if isinstance(record.get("propagate"), bool) else True,
            "reason": str(record.get("reason") or "").strip(),
            "confidence": confidence_value,
            "issues": [str(issue).strip() for issue in record.get("issues", []) if str(issue).strip()],
        }


# Validates raw and mapped CSV import rows before persistence.
class CsvImportRecordValidator:
    # Reports missing or malformed fields in the original CSV row.
    """Encapsulates csv import record validator behavior."""
    def validate_raw_row(self, raw_row: dict[str, Any]) -> list[str]:
        """Perform validate raw row."""
        issues = []
        source_system_id = read_first_value(raw_row, CSV_FIELD_PATTERNS["sourceSystemId"])
        protocol = read_first_value(raw_row, CSV_FIELD_PATTERNS["protocol"])
        propagate_value = read_first_value(raw_row, CSV_FIELD_PATTERNS["propagate"])
        interaction_type = read_first_value(raw_row, CSV_FIELD_PATTERNS["interactionType"])
        impact = read_first_value(raw_row, CSV_FIELD_PATTERNS["impact"])
        has_target = bool(read_first_value(raw_row, CSV_FIELD_PATTERNS["targetSystemId"]))

        if not source_system_id:
            issues.append("Missing source system identifier.")
        if has_target and not protocol:
            issues.append("Missing protocol.")
        if has_target and not interaction_type:
            issues.append("Missing interaction type.")
        if has_target and not impact:
            issues.append("Missing impact.")
        if has_target and not propagate_value:
            issues.append("Missing propagate value.")
        elif has_target and parse_boolean(propagate_value) is None:
            issues.append(f'Invalid propagate value "{propagate_value}". Use only true or false.')

        return issues

    # Reports issues remaining after a row has been mapped and canonicalized.
    def validate_mapped_record(self, record: dict[str, Any]) -> list[str]:
        """Perform validate mapped record."""
        issues = list(dict.fromkeys(record.get("issues", [])))
        if record.get("action") == "skip":
            return issues

        if not record.get("sourceSystemId"):
            issues.append("Mapped row is missing sourceSystemId.")
        has_target = bool(record.get("targetSystemId"))
        if has_target and not record.get("protocol"):
            issues.append("Mapped row is missing protocol.")
        if has_target and not record.get("interactionType"):
            issues.append("Mapped row is missing interactionType.")
        if has_target and not record.get("impact"):
            issues.append("Mapped row is missing impact.")
        if record.get("sourceSystemType") and record.get("sourceSystemType") not in ["Internal", "External"]:
            issues.append("sourceSystemType must be Internal or External when provided.")
        if record.get("sourceTier") and record["sourceTier"] not in ALLOWED_TIERS:
            issues.append(f"source_tier must be one of {', '.join(sorted(ALLOWED_TIERS))}.")
        if record.get("impact") and record["impact"] not in ALLOWED_IMPACTS:
            issues.append(f"impact must be one of {', '.join(sorted(ALLOWED_IMPACTS))}.")

        return issues


# Builds a corrected CSV document from editable preview rows.
class EditableCsvBuilder:
    """Encapsulates editable csv builder behavior."""
    def __init__(self):
        """Internal helper for initialize the instance."""
        self.headers = IMPORT_HEADERS

    # Builds the final serialized representation from accumulated rows.
    def build(self, rows: list[dict[str, Any]]) -> str:
        """Perform build."""
        output = io.StringIO()
        writer = csv.writer(output, lineterminator="\n")
        writer.writerow(self.headers)
        for row in rows:
            mapped = row.get("mapped", {})
            has_target = bool(mapped.get("targetSystemId"))
            writer.writerow(
                [
                    mapped.get("sourceSystemId", ""),
                    mapped.get("sourceDisplayName", ""),
                    mapped.get("sourceSystemType", ""),
                    mapped.get("sourceTier", ""),
                    mapped.get("sourceComponentKind", ""),
                    mapped.get("sourceOwnerDomain", ""),
                    mapped.get("targetSystemId", ""),
                    mapped.get("protocol", "") if has_target else "",
                    mapped.get("interactionType", "") if has_target else "",
                    mapped.get("impact", "") if has_target else "",
                    str(mapped.get("propagate", "")).lower()
                    if has_target and isinstance(mapped.get("propagate"), bool)
                    else mapped.get("propagate", "") if has_target else "",
                    mapped.get("reason", "") if has_target else "",
                ]
            )
        return output.getvalue().rstrip("\n")


# Resolves imported system references against known graph system IDs.
# Canonicalization keeps imported relationships attached to stable System
# identifiers, which is more useful for graph traversal than storing aliases.
class SystemReferenceCanonicalizer:
    """Encapsulates system reference canonicalizer behavior."""
    def __init__(self, resolver: SystemReferenceResolver | None = None):
        """Internal helper for initialize the instance."""
        self.resolver = resolver or SystemReferenceResolver()

    # Canonicalizes source and target IDs while preserving validation issues.
    def canonicalize(
        self,
        raw_row: dict[str, Any],
        mapped_record: dict[str, Any],
        filename: str,
    ) -> dict[str, Any]:
        """Perform canonicalize."""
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
        """Internal helper for canonicalize field."""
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
    """Encapsulates csv import service behavior."""
    def __init__(
        self,
        graph_service: GraphService | None = None,
        parser: CsvTextParser | None = None,
        row_mapper: CsvImportRowMapper | None = None,
        validator: CsvImportRecordValidator | None = None,
        canonicalizer: SystemReferenceCanonicalizer | None = None,
        editable_csv_builder: EditableCsvBuilder | None = None,
    ):
        """Internal helper for initialize the instance."""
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
        """Perform import dependencies."""
        csv_text = str(payload.get("csvText") or "")
        apply_import = bool(payload.get("apply"))
        filename = str(payload.get("filename") or "").strip()
        parsed = self.parser.parse(csv_text)
        mapped_rows = []

        # Preview and apply use the same mapping/validation path so the user
        # sees the exact rows that would be written before persistence occurs.
        for index, raw_row in enumerate(parsed["rows"]):
            mapped_rows.append(self.map_import_row(raw_row, index, filename))

        planned_source_ids = self.collect_planned_source_ids(mapped_rows)
        self.mark_missing_targets(mapped_rows, planned_source_ids)
        self.mark_duplicate_rows(mapped_rows)
        has_validation_errors = any(row["issues"] for row in mapped_rows)
        counts = self.persist_valid_rows(mapped_rows, apply_import, has_validation_errors)

        return {
            "parsedRowCount": len(parsed["rows"]),
            "importedCount": counts["importedCount"],
            "skippedCount": counts["skippedCount"],
            "hasValidationErrors": has_validation_errors,
            "editableCsv": self.editable_csv_builder.build(mapped_rows),
            "rows": mapped_rows,
        }

    # Collects source IDs that this same CSV batch can create before edges run.
    def collect_planned_source_ids(self, rows: list[dict[str, Any]]) -> set[str]:
        """Perform collect planned source ids."""
        return {
            normalize_identifier(row.get("mapped", {}).get("sourceSystemId"))
            for row in rows
            if row.get("mapped", {}).get("action") == "upsert"
            and row.get("mapped", {}).get("sourceSystemId")
        }

    # Converts one parsed CSV row into preview data with mapped fields and issues.
    def map_import_row(self, raw_row: dict[str, Any], index: int, filename: str) -> dict[str, Any]:
        """Perform map import row."""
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
        """Perform mark duplicate rows."""
        first_row_by_key: dict[tuple[str, ...], int] = {}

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
    def build_duplicate_key(self, mapped: dict[str, Any]) -> tuple[str, ...] | None:
        """Build duplicate key."""
        source_system_id = str(mapped.get("sourceSystemId") or "").strip().lower()
        target_system_id = str(mapped.get("targetSystemId") or "").strip().lower()
        protocol = str(mapped.get("protocol") or "").strip().lower()
        interaction_type = str(mapped.get("interactionType") or "").strip().lower()

        if not source_system_id:
            return None
        if not target_system_id:
            return ("node", source_system_id)
        if not protocol:
            return None

        return ("edge", source_system_id, target_system_id, protocol, interaction_type)

    # Flags edge rows whose target is neither in Neo4j nor planned in this CSV.
    def mark_missing_targets(self, rows: list[dict[str, Any]], planned_source_ids: set[str]) -> None:
        """Perform mark missing targets."""
        existing_target_cache: dict[str, bool] = {}

        for row in rows:
            mapped = row.get("mapped", {})
            target_system_id = str(mapped.get("targetSystemId") or "").strip()
            if not target_system_id:
                continue

            normalized_target_id = normalize_identifier(target_system_id)
            if normalized_target_id in planned_source_ids:
                continue

            if normalized_target_id not in existing_target_cache:
                existing_target_cache[normalized_target_id] = bool(
                    self.graph_service.get_system_by_id(target_system_id)
                )

            if not existing_target_cache[normalized_target_id]:
                issue = f'Target system "{target_system_id}" does not exist.'
                self.add_unique_issue(row, issue)
                self.add_unique_issue(mapped, issue)

    # Adds a validation issue only if it is not already present.
    def add_unique_issue(self, target: dict[str, Any], issue: str) -> None:
        """Perform add unique issue."""
        issues = target.setdefault("issues", [])
        if issue not in issues:
            issues.append(issue)

    # Writes valid mapped rows when apply mode is enabled.
    def persist_valid_rows(
        self,
        rows: list[dict[str, Any]],
        apply_import: bool,
        has_validation_errors: bool,
    ) -> dict[str, int]:
        # The import is all-or-nothing for validation errors: one bad row keeps
        # the batch in preview/edit mode instead of partially updating Neo4j.
        """Perform persist valid rows."""
        if not apply_import or has_validation_errors:
            return {"importedCount": 0, "skippedCount": len(rows)}

        imported_count = sum(1 for row in rows if row["mapped"].get("action") == "upsert")
        skipped_count = sum(1 for row in rows if row["mapped"].get("action") != "upsert")
        persisted_node_ids: set[str] = set()
        for row in rows:
            if row["mapped"].get("action") == "upsert":
                normalized_source_id = normalize_identifier(row["mapped"].get("sourceSystemId"))
                if normalized_source_id not in persisted_node_ids:
                    row["persisted"] = self.graph_service.upsert_system_node(row["mapped"])
                    persisted_node_ids.add(normalized_source_id)
                elif not row["mapped"].get("targetSystemId"):
                    row["persisted"] = self.graph_service.upsert_system_node(row["mapped"])

        for row in rows:
            if row["mapped"].get("action") == "upsert" and row["mapped"].get("targetSystemId"):
                row["persisted"] = self.graph_service.upsert_dependency_row(row["mapped"])

        return {"importedCount": imported_count, "skippedCount": skipped_count}