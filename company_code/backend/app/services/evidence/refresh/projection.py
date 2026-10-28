"""Strict, source-scoped search projection with retryable failure reporting."""

from urllib.error import HTTPError

from ..opensearch_trial import OpenSearchEvidenceIndex


class RefreshProjection:
    def __init__(self, settings):
        self.index = OpenSearchEvidenceIndex(settings)

    def inspect(self, source):
        """Read-only compatibility/count check; an absent index is repairable."""
        try:
            mapping = self.index._request("GET", f"/{self.index.index}/_mapping")
        except HTTPError as error:
            if error.code == 404:
                return -1
            raise
        if len(mapping) != 1:
            raise ValueError("Refresh requires one concrete document index, not a multi-index alias.")
        properties = next(iter(mapping.values()))["mappings"]["properties"]
        if properties.get("embedding", {}).get("dimension") != self.index.dimensions:
            raise ValueError("OpenSearch vector dimensions differ; configure a compatible fresh document index first.")
        query = self._source_query(source)
        return int(self.index._request("POST", f"/{self.index.index}/_count", {"query": query})["count"])

    @staticmethod
    def _source_query(source):
        return {"bool": {"filter": [{"term": {"sourceId": str(source["id"])}},
                                     {"term": {"scopeId": source["scope_id"]}}]}}

    def replace(self, source, rows):
        """Index replacements first, then remove only obsolete IDs for this source."""
        self.index.ensure_index()
        for offset in range(0, len(rows), 100):
            self.index.index_chunks(rows[offset:offset + 100])
        self.index._request("POST", f"/{self.index.index}/_refresh")
        query = self._source_query(source)
        query["bool"]["must_not"] = [{"ids": {"values": [str(row["id"]) for row in rows]}}]
        result = self.index._request("POST", f"/{self.index.index}/_delete_by_query?refresh=true", {"query": query})
        if result.get("timed_out") or result.get("failures") or result.get("version_conflicts"):
            raise RuntimeError("OpenSearch cleanup was incomplete; rerun the same refresh command.")
        if self.inspect(source) != len(rows):
            raise RuntimeError("OpenSearch count differs from Postgres; rerun the same refresh command.")
