"""Tests for safe simplified-schema migration auditing."""

import pytest

from backend.app.services.graph import GraphSchemaMigrationService


class StubRepository:
    def __init__(self, records):
        self.records = records
        self.applied = False

    def inspect_simplified_schema(self):
        return self.records

    def apply_simplified_schema(self):
        self.applied = True
        return {"nodeCount": len(self.records), "relationshipCount": 1}


def test_migration_audit_blocks_collisions_and_invalid_types():
    repository = StubRepository([
        {"systemId": "a", "name": "Payment App", "normalizedName": "paymentapp", "systemType": "Internal"},
        {"systemId": "b", "name": "Payment-App", "normalizedName": "paymentapp", "systemType": "Unknown"},
    ])
    service = GraphSchemaMigrationService(repository)
    audit = service.inspect()
    assert audit["canApply"] is False
    assert audit["collisions"][0]["systemIds"] == ["a", "b"]
    with pytest.raises(ValueError, match="migration is blocked"):
        service.apply()
    assert repository.applied is False


def test_migration_applies_after_clean_audit():
    repository = StubRepository([
        {"systemId": "a", "name": "Payment App", "normalizedName": "paymentapp", "systemType": "Internal"}
    ])
    result = GraphSchemaMigrationService(repository).apply()
    assert result["applied"] == {"nodeCount": 1, "relationshipCount": 1}
    assert repository.applied is True
