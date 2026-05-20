from backend.app.services.csv_import_service import CsvImportService


class NoopCanonicalizer:
    def canonicalize(self, _raw_row, mapped_record, _filename):
        return mapped_record


class SpyGraphService:
    def __init__(self):
        self.persisted_rows = []

    def upsert_dependency_row(self, payload):
        self.persisted_rows.append(payload)
        return {
            "sourceSystemId": payload["sourceSystemId"],
            "targetSystemId": payload["targetSystemId"],
            "protocol": payload["protocol"],
            "propagate": payload["propagate"],
        }


def make_service(graph_service=None):
    return CsvImportService(
        graph_service=graph_service or SpyGraphService(),
        canonicalizer=NoopCanonicalizer(),
    )


def test_csv_import_preview_flags_duplicate_dependency_rows():
    service = make_service()
    csv_text = "\n".join(
        [
            "source_system_id,target_system_id,source_system_type,protocol,propagate",
            "AUTH-SVC,PAYMENTS-SVC,Internal,HTTP,true",
            "auth-svc,payments-svc,Internal,http,true",
        ]
    )

    result = service.import_dependencies({"csvText": csv_text, "apply": False})

    assert result["hasValidationErrors"] is True
    assert result["importedCount"] == 0
    assert result["skippedCount"] == 2
    assert result["rows"][0]["issues"] == []
    assert result["rows"][1]["issues"] == ["Duplicate dependency row. Matches row 2."]
    assert result["rows"][1]["mapped"]["issues"] == ["Duplicate dependency row. Matches row 2."]


def test_csv_import_apply_does_not_persist_when_duplicate_exists():
    graph_service = SpyGraphService()
    service = make_service(graph_service)
    csv_text = "\n".join(
        [
            "source_system_id,target_system_id,source_system_type,protocol,propagate",
            "AUTH-SVC,PAYMENTS-SVC,Internal,HTTP,true",
            "AUTH-SVC,PAYMENTS-SVC,Internal,HTTP,true",
        ]
    )

    result = service.import_dependencies({"csvText": csv_text, "apply": True})

    assert result["hasValidationErrors"] is True
    assert result["importedCount"] == 0
    assert result["skippedCount"] == 2
    assert graph_service.persisted_rows == []
