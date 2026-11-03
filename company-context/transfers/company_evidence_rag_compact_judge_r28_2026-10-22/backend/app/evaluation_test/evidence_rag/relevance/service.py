"""Bounded, cached passage judgments that never replace human benchmark labels."""

from time import perf_counter
from typing import Any, Callable

from .cache import JudgmentCache, fingerprint
from .contract import PURPOSE, RUBRIC_VERSION, build_prompt, validate_cached_judgment, validate_response


class EvidenceRelevanceJudge:
    BATCH_SIZE = 5

    def __init__(self, *, model: str, client_factory: Callable, cache: JudgmentCache | None = None,
                 route_fingerprint: str = "configured", rubric_version: str = RUBRIC_VERSION):
        if not str(model).strip():
            raise ValueError("Configure AI_VERIFIER_MODEL or an explicit evaluation judge model.")
        self.model = model
        self.client_factory = client_factory
        self.cache = cache or JudgmentCache()
        self.route_fingerprint = route_fingerprint
        self.rubric_version = rubric_version
        self._client = None
        self.batch_requests = self.cache_hits = self.error_count = self.cache_errors = 0
        self.latency_ms = 0.0
        self.case_details = []

    def judge_case(self, case: dict, passages: list[dict], *, scope_id: str, limit: int) -> dict:
        """Label all returned IDs, even after a deterministic answer hit."""
        if case["expectedOutcome"] == "insufficient_evidence":
            return {"score": None, "status": "not_applicable"}
        started = perf_counter()
        context = {
            "question": case["question"], "expectedFacts": case.get("expectedAnswerSpans") or [],
            "systemIds": case.get("systemIds") or [], "filters": case.get("filters") or {},
        }
        unique, errors = {}, []
        for row in passages[:limit]:
            source_id, chunk_id = str(row.get("sourceId") or ""), str(row.get("chunkId") or "")
            identity = (source_id, chunk_id)
            item = {
                "sourceId": source_id, "chunkId": chunk_id, "text": str(row.get("text") or ""),
                "section": str(row.get("section") or ""), "citation": str(row.get("citation") or ""),
            }
            if not all(identity) or (identity in unique and unique[identity] != item):
                errors.append("invalid_or_conflicting_passage_identity")
            unique[identity] = item
        if errors:
            self.error_count += 1
        items = []
        for item in unique.values():
            key = fingerprint({"model": self.model, "route": self.route_fingerprint,
                               "rubric": self.rubric_version, "scope": scope_id,
                               "context": context, "passage": item})
            items.append({"id": key, **item})
        judgments, pending = {}, []
        for item in items:
            cached = self.cache.entries.get(item["id"])
            try:
                if cached is None:
                    raise ValueError("Not cached.")
                judgments[item["id"]] = validate_cached_judgment(cached)
                self.cache_hits += 1
            except (TypeError, ValueError):
                pending.append(item)
        if not errors:
            for offset in range(0, len(pending), self.BATCH_SIZE):
                batch = pending[offset:offset + self.BATCH_SIZE]
                self.batch_requests += 1
                try:
                    if self._client is None:
                        self._client = self.client_factory()
                    # Inherit the configured client's budget instead of capping verifier output here.
                    raw = self._client.generate_text(build_prompt(context, batch), PURPOSE)
                    validated = validate_response(raw, batch)
                except Exception as error:
                    category = (
                        "output_truncated" if "finish_reason=length" in str(error) else
                        "invalid_judgment" if isinstance(error, (ValueError, TypeError)) else "provider_error"
                    )
                    errors.append(category)
                    self.error_count += 1
                    continue
                judgments.update(validated)
                self.cache.entries.update(validated)
                try:
                    self.cache.save()
                except OSError:
                    self.cache_errors += 1
        uncertain = sum(row["judgment"] == "uncertain" for row in judgments.values())
        relevant = sum(row["judgment"] == "relevant" for row in judgments.values())
        status = "error" if errors else "uncertain" if uncertain else "scored"
        metric = {
            "k": limit, "score": round(relevant / limit, 4) if status == "scored" else None,
            "status": status, "relevantPassages": relevant, "uncertainPassages": uncertain,
            "judgedPassages": len(judgments), "returnedPassages": len(passages[:limit]),
        }
        duration = round((perf_counter() - started) * 1000, 3)
        self.latency_ms += duration
        self.case_details.append({
            "caseId": case["caseId"], "context": context, "precision": metric,
            "latencyMs": duration, "errors": errors,
            "passages": [{**item, **judgments.get(item["id"], {"judgment": "error"})} for item in items],
        })
        return metric

    def metadata(self) -> dict[str, Any]:
        return {
            "model": self.model, "rubricVersion": self.rubric_version,
            "routeFingerprint": self.route_fingerprint,
            "batchRequests": self.batch_requests, "cacheHits": self.cache_hits,
            "errorCount": self.error_count, "cacheErrorCount": self.cache_errors,
            "cacheWarnings": self.cache.warnings, "judgeLatencyMs": round(self.latency_ms, 3),
            "labelSource": "ai", "batchSize": self.BATCH_SIZE,
        }

    def details(self) -> dict:
        return {**self.metadata(), "cases": self.case_details}
