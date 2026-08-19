"""Preview and apply the canonical five-column dependency CSV format."""

import csv
import io
from typing import Any

from ..graph import GraphService
from ..graph.system_reference_resolver import edit_distance
from .csv_import_fields import (
    CANONICAL_IMPORT_HEADERS,
    CSV_FIELD_PATTERNS,
    LEGACY_HEADERS,
    normalize_header,
    normalize_node_name,
    normalize_system_type,
    parse_boolean,
    read_first_value,
    slugify_node_name,
)

ALLOWED_SYSTEM_TYPES = {"Internal", "External"}


class CsvTextParser:
    """Parse CSV text into normalized headers and non-empty rows."""

    def parse(self, csv_text: str) -> dict[str, Any]:
        reader = csv.reader(io.StringIO(str(csv_text or "").lstrip("\ufeff")))
        rows = [row for row in reader if any(str(cell).strip() for cell in row)]
        if not rows:
            return {"headers": [], "rows": []}
        headers = [normalize_header(header) for header in rows[0]]
        return {
            "headers": headers,
            "rows": [
                {header: values[index].strip() if index < len(values) else "" for index, header in enumerate(headers)}
                for values in rows[1:]
            ],
        }


class CsvImportRowMapper:
    """Map canonical and transitional legacy rows to the new import contract."""

    def map(self, raw_row: dict[str, Any]) -> dict[str, Any]:
        source_id = read_first_value(raw_row, CSV_FIELD_PATTERNS["sourceSystemId"])
        source_name = read_first_value(raw_row, CSV_FIELD_PATTERNS["sourceNodeName"]) or source_id
        propagate_text = read_first_value(raw_row, CSV_FIELD_PATTERNS["propagate"])
        return {
            "action": "upsert" if source_name else "skip",
            "sourceNodeName": source_name,
            "sourceNodeType": normalize_system_type(read_first_value(raw_row, CSV_FIELD_PATTERNS["sourceNodeType"])),
            "targetNodeName": read_first_value(raw_row, CSV_FIELD_PATTERNS["targetNodeName"]),
            "targetNodeType": normalize_system_type(read_first_value(raw_row, CSV_FIELD_PATTERNS["targetNodeType"])),
            "protocol": read_first_value(raw_row, CSV_FIELD_PATTERNS["protocol"]),
            "propagate": parse_boolean(propagate_text),
            "propagateText": propagate_text,
            "sourceSystemId": source_id,
            "targetSystemId": "",
            "targetResolution": {"status": "not_applicable", "candidates": []},
            "confidence": 1.0,
            "issues": [],
            "warnings": [],
        }


class EditableCsvBuilder:
    """Serialize preview rows using only the canonical five columns."""

    def build(self, rows: list[dict[str, Any]]) -> str:
        output = io.StringIO()
        writer = csv.writer(output, lineterminator="\n")
        writer.writerow(CANONICAL_IMPORT_HEADERS)
        for row in rows:
            mapped = row.get("mapped", {})
            has_target = bool(mapped.get("targetNodeName"))
            writer.writerow(
                [
                    mapped.get("sourceSystemId", ""),
                    mapped.get("sourceNodeName", ""),
                    mapped.get("sourceNodeType", ""),
                    mapped.get("targetNodeName", "") if has_target else "",
                    mapped.get("targetNodeType", "") if has_target else "",
                    mapped.get("protocol", "") if has_target else "",
                    str(mapped.get("propagate")).lower() if has_target and isinstance(mapped.get("propagate"), bool) else "",
                ]
            )
        return output.getvalue().rstrip("\n")


class CsvImportService:
    """Coordinate parsing, safe name resolution, validation, and atomic writes."""

    def __init__(self, graph_service: GraphService | None = None, parser: CsvTextParser | None = None, row_mapper: CsvImportRowMapper | None = None, editable_csv_builder: EditableCsvBuilder | None = None, **_legacy_dependencies: Any):
        self.graph_service = graph_service or GraphService()
        self.parser = parser or CsvTextParser()
        self.row_mapper = row_mapper or CsvImportRowMapper()
        self.editable_csv_builder = editable_csv_builder or EditableCsvBuilder()

    def import_dependencies(self, payload: dict[str, Any]) -> dict[str, Any]:
        parsed = self.parser.parse(str(payload.get("csvText") or ""))
        legacy_headers = sorted(set(parsed["headers"]) & LEGACY_HEADERS)
        catalog = self._load_catalog()
        used_ids = {str(item["systemId"]).lower() for item in catalog}
        rows = [self._build_row(raw, index, legacy_headers) for index, raw in enumerate(parsed["rows"])]

        planned_by_name: dict[str, dict[str, Any]] = {}
        for row in rows:
            self._resolve_source(row, catalog, planned_by_name, used_ids)
        resolution_catalog = [*catalog, *planned_by_name.values()]
        for row in rows:
            self._resolve_target(row, resolution_catalog, planned_by_name, used_ids)
        self._mark_duplicates(rows)

        has_errors = any(row["issues"] for row in rows)
        if bool(payload.get("apply")) and not has_errors:
            self._persist(rows)

        imported_count = sum(1 for row in rows if row["persisted"] is not None)
        return {
            "parsedRowCount": len(rows),
            "importedCount": imported_count,
            "skippedCount": len(rows) - imported_count,
            "hasValidationErrors": has_errors,
            "hasWarnings": any(row["warnings"] for row in rows),
            "warnings": [f"Legacy CSV columns are deprecated and ignored: {', '.join(legacy_headers)}."] if legacy_headers else [],
            "editableCsv": self.editable_csv_builder.build(rows),
            "rows": rows,
        }

    def _build_row(self, raw: dict[str, Any], index: int, legacy_headers: list[str]) -> dict[str, Any]:
        mapped = self.row_mapper.map(raw)
        issues = mapped["issues"]
        if not mapped["sourceNodeName"]:
            issues.append("Missing source node name.")
        if not mapped["sourceSystemId"] and mapped["sourceNodeType"] not in ALLOWED_SYSTEM_TYPES:
            issues.append("Source node type must be Internal or External.")
        has_target = bool(mapped["targetNodeName"])
        if not has_target and mapped["targetNodeType"]:
            issues.append("Target node type requires a target node name.")
        if not has_target and mapped["protocol"]:
            issues.append("Protocol must be blank for a node-only row.")
        if has_target and not mapped["protocol"]:
            issues.append("Missing protocol value.")
        if not has_target and mapped["propagateText"]:
            issues.append("Propagate must be blank for a node-only row.")
        if has_target and not mapped["propagateText"]:
            issues.append("Missing propagate value.")
        elif has_target and mapped["propagate"] is None:
            issues.append(f'Invalid propagate value "{mapped["propagateText"]}". Use only true or false.')
        if mapped["targetNodeType"] and mapped["targetNodeType"] not in ALLOWED_SYSTEM_TYPES:
            issues.append("Target node type must be Internal or External when provided.")
        if legacy_headers:
            mapped["warnings"].append("This legacy row was converted to the five-column import model.")
        return {"rowNumber": index + 2, "raw": raw, "mapped": mapped, "issues": issues, "warnings": mapped["warnings"], "persisted": None}

    def _load_catalog(self) -> list[dict[str, str]]:
        if hasattr(self.graph_service, "list_system_records"):
            return [self._canonical_catalog_item(item) for item in self.graph_service.list_system_records()]
        records = []
        for system_id in self.graph_service.list_systems():
            item = self.graph_service.get_system_by_id(system_id) or {"systemId": system_id}
            records.append(self._canonical_catalog_item(item))
        return records

    @staticmethod
    def _canonical_catalog_item(item: dict[str, Any]) -> dict[str, str]:
        properties = item.get("properties") if isinstance(item.get("properties"), dict) else {}
        system_id = str(item.get("systemId") or item.get("id") or properties.get("systemId") or "").strip()
        name = str(item.get("name") or properties.get("name") or properties.get("displayName") or system_id).strip()
        return {"systemId": system_id, "name": name, "normalizedName": normalize_node_name(name), "systemType": str(item.get("systemType") or properties.get("systemType") or "").strip()}

    def _resolve_source(self, row: dict[str, Any], catalog: list[dict[str, str]], planned: dict[str, dict[str, str]], used_ids: set[str]) -> None:
        mapped = row["mapped"]
        requested_id = str(mapped.get("sourceSystemId") or "").strip()
        if requested_id:
            existing_by_id = next((item for item in catalog if item["systemId"].lower() == requested_id.lower()), None)
            if existing_by_id:
                # A selected stable ID identifies an existing node unambiguously.
                # Keep the database identity authoritative instead of guessing from a name.
                mapped["sourceSystemId"] = existing_by_id["systemId"]
                mapped["sourceNodeName"] = existing_by_id["name"]
                mapped["sourceNodeType"] = existing_by_id["systemType"]
                return
        normalized = normalize_node_name(mapped["sourceNodeName"])
        exact = next((item for item in [*catalog, *planned.values()] if item["normalizedName"] == normalized), None)
        if exact:
            mapped["sourceSystemId"] = exact["systemId"]
            if exact["systemType"] and exact["systemType"] != mapped["sourceNodeType"]:
                self._add_issue(row, f'Source node "{mapped["sourceNodeName"]}" already exists as {exact["systemType"]}.')
            return
        if mapped["sourceNodeType"] not in ALLOWED_SYSTEM_TYPES:
            self._add_issue(row, "Source node type must be Internal or External.")
            return
        system_id = self._allocate_id(requested_id or mapped["sourceNodeName"], used_ids, preserve=bool(requested_id))
        item = {"systemId": system_id, "name": mapped["sourceNodeName"], "normalizedName": normalized, "systemType": mapped["sourceNodeType"]}
        planned[normalized] = item
        mapped["sourceSystemId"] = system_id
        suggestions = self._rank_typo_candidates(mapped["sourceNodeName"], catalog)
        if suggestions:
            mapped["warnings"].append(f'New source resembles existing node(s): {", ".join(item["name"] for item in suggestions[:3])}.')

    def _resolve_target(self, row: dict[str, Any], catalog: list[dict[str, str]], planned: dict[str, dict[str, str]], used_ids: set[str]) -> None:
        mapped = row["mapped"]
        name = mapped["targetNodeName"]
        if not name:
            return
        normalized = normalize_node_name(name)
        exact = [item for item in catalog if item["normalizedName"] == normalized]
        if exact:
            self._set_target_resolution(row, exact[0], "resolved", "Exact or normalized name match")
        elif mapped["targetNodeType"]:
            # A type is required only when the CSV intends to create a target.
            # Prefer that explicit instruction over fuzzy matching so nearby new
            # names such as system_a and system_b never collapse into one node.
            system_id = self._allocate_id(name, used_ids)
            item = {"systemId": system_id, "name": name, "normalizedName": normalized, "systemType": mapped["targetNodeType"]}
            planned[normalized] = item
            catalog.append(item)
            self._set_target_resolution(row, item, "created", "No exact target matched; a new target is planned")
        else:
            typo = self._rank_typo_candidates(name, catalog)
            if len(typo) == 1:
                self._set_target_resolution(row, typo[0], "resolved", "Unique name typo within two edits")
            elif len(typo) > 1:
                mapped["targetResolution"] = {"status": "ambiguous", "resolvedSystemId": None, "resolvedNodeName": None, "matchReason": "Multiple names are within two edits", "candidates": typo[:6]}
                self._add_issue(row, f'Target node "{name}" is ambiguous. Candidates: {", ".join(item["name"] for item in typo[:3])}.')
            else:
                partial = [item for item in catalog if normalized and (normalized in item["normalizedName"] or item["normalizedName"] in normalized)]
                if partial:
                    mapped["targetResolution"] = {"status": "ambiguous", "resolvedSystemId": None, "resolvedNodeName": None, "matchReason": "Partial matches require confirmation", "candidates": partial[:6]}
                    self._add_issue(row, f'Target node "{name}" has partial matches that require correction: {", ".join(item["name"] for item in partial[:3])}.')
                else:
                    mapped["targetResolution"] = {"status": "not_found", "resolvedSystemId": None, "resolvedNodeName": None, "matchReason": "No existing target matched", "candidates": []}
                    self._add_issue(row, "Target node type is required when creating a new target.")

    def _set_target_resolution(self, row: dict[str, Any], item: dict[str, str], status: str, reason: str) -> None:
        mapped = row["mapped"]
        mapped["targetSystemId"] = item["systemId"]
        mapped["targetResolution"] = {"status": status, "resolvedSystemId": item["systemId"], "resolvedNodeName": item["name"], "matchReason": reason, "candidates": []}
        if mapped["targetNodeType"] and item["systemType"] and mapped["targetNodeType"] != item["systemType"]:
            self._add_issue(row, f'Target node "{item["name"]}" already exists as {item["systemType"]}.')

    @staticmethod
    def _rank_typo_candidates(name: str, catalog: list[dict[str, str]]) -> list[dict[str, str]]:
        normalized = normalize_node_name(name)
        return [item for item in catalog if item["normalizedName"] != normalized and edit_distance(normalized, item["normalizedName"], 2) <= 2]

    @staticmethod
    def _allocate_id(value: str, used_ids: set[str], preserve: bool = False) -> str:
        base = str(value).strip() if preserve else slugify_node_name(value)
        candidate = base
        suffix = 2
        while candidate.lower() in used_ids:
            candidate = f"{base}-{suffix}"
            suffix += 1
        used_ids.add(candidate.lower())
        return candidate

    def _mark_duplicates(self, rows: list[dict[str, Any]]) -> None:
        first_by_key: dict[tuple[str, ...], int] = {}
        for row in rows:
            mapped = row["mapped"]
            source_id = mapped.get("sourceSystemId")
            target_id = mapped.get("targetSystemId")
            if not source_id:
                continue
            key = ("edge", source_id.lower(), target_id.lower()) if target_id else ("node", source_id.lower())
            if key in first_by_key:
                self._add_issue(row, f"Duplicate dependency row. Matches row {first_by_key[key]}.")
            else:
                first_by_key[key] = row["rowNumber"]

    def _persist(self, rows: list[dict[str, Any]]) -> None:
        nodes: dict[str, dict[str, Any]] = {}
        for row in rows:
            mapped = row["mapped"]
            nodes[mapped["sourceSystemId"]] = {"systemId": mapped["sourceSystemId"], "name": mapped["sourceNodeName"], "systemType": mapped["sourceNodeType"]}
            resolution = mapped["targetResolution"]
            if resolution.get("status") == "created":
                nodes[mapped["targetSystemId"]] = {"systemId": mapped["targetSystemId"], "name": mapped["targetNodeName"], "systemType": mapped["targetNodeType"]}
        for node in nodes.values():
            self.graph_service.upsert_system_node(node)
        for row in rows:
            mapped = row["mapped"]
            if mapped.get("targetSystemId"):
                row["persisted"] = self.graph_service.upsert_dependency_row({"sourceSystemId": mapped["sourceSystemId"], "targetSystemId": mapped["targetSystemId"], "protocol": mapped["protocol"], "propagate": mapped["propagate"]})
            else:
                row["persisted"] = {**nodes[mapped["sourceSystemId"]], "targetSystemId": ""}

    @staticmethod
    def _add_issue(row: dict[str, Any], issue: str) -> None:
        if issue not in row["issues"]:
            row["issues"].append(issue)
        if issue not in row["mapped"]["issues"]:
            row["mapped"]["issues"].append(issue)
