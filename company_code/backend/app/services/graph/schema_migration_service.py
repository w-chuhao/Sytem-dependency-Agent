"""Safe, idempotent migration into the simplified dependency graph schema."""

from collections import defaultdict
from typing import Any

from ...repositories.neo4j_graph_repository import Neo4jGraphRepository


class GraphSchemaMigrationService:
    """Audit name collisions before applying destructive property cleanup."""

    def __init__(self, repository: Neo4jGraphRepository | None = None):
        self.repository = repository or Neo4jGraphRepository()

    def inspect(self) -> dict[str, Any]:
        records = self.repository.inspect_simplified_schema()
        by_name: dict[str, list[str]] = defaultdict(list)
        missing_names: list[str] = []
        invalid_types: list[dict[str, str]] = []
        for record in records:
            system_id = str(record.get("systemId") or "")
            name = str(record.get("name") or "").strip()
            normalized = str(record.get("normalizedName") or "").strip()
            system_type = str(record.get("systemType") or "").strip()
            if not name or not normalized:
                missing_names.append(system_id)
            else:
                by_name[normalized].append(system_id)
            if system_type not in {"Internal", "External"}:
                invalid_types.append({"systemId": system_id, "systemType": system_type})
        collisions = [
            {"normalizedName": name, "systemIds": system_ids}
            for name, system_ids in sorted(by_name.items())
            if len(system_ids) > 1
        ]
        return {
            "nodeCount": len(records),
            "missingNames": missing_names,
            "invalidTypes": invalid_types,
            "collisions": collisions,
            "canApply": not missing_names and not invalid_types and not collisions,
        }

    def apply(self) -> dict[str, Any]:
        audit = self.inspect()
        if not audit["canApply"]:
            raise ValueError("Graph schema migration is blocked; resolve the reported names, types, and collisions first.")
        return {"audit": audit, "applied": self.repository.apply_simplified_schema()}
