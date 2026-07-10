"""Deterministic memories and labeled queries for retrieval evaluation."""

from typing import Any
from uuid import UUID, uuid5


FIXTURE_NAMESPACE = UUID("f86de902-638e-4fa2-9af9-0b5cd52d82e8")
SCENARIO_COUNT = 16
DOMAINS = ("payment", "checkout", "billing", "catalog", "identity", "shipping", "inventory", "reporting")
SYMPTOMS = (
    "timeout spikes",
    "delayed responses",
    "intermittent request failures",
    "stale reads",
    "connection resets",
    "retry queue growth",
    "high request latency",
    "partial availability",
    "failed background jobs",
    "error rate increases",
)
CAUSES = (
    "database connection pool exhaustion",
    "downstream gateway latency",
    "replica lag after failover",
    "worker saturation",
    "cache invalidation backlog",
    "message broker redelivery pressure",
    "expired service credentials",
    "deployment configuration drift",
    "rate limiting from a dependency",
    "DNS resolution instability",
)
RESOLUTIONS = (
    "increasing the database pool and recycling workers",
    "stabilizing the downstream gateway and draining retries",
    "waiting for replica recovery and warming application caches",
    "scaling workers and clearing the oldest queued work",
    "repairing cache invalidation and rebuilding affected entries",
    "reducing redelivery pressure and restarting consumers",
    "rotating the service credential and refreshing running tasks",
    "restoring the approved deployment configuration",
    "coordinating a rate-limit increase and adding backoff",
    "restoring DNS health and refreshing resolver caches",
)


def _stable_id(kind: str, number: int) -> str:
    return str(uuid5(FIXTURE_NAMESPACE, f"{kind}:{number}"))


def build_retrieval_fixture() -> dict[str, list[dict[str, Any]]]:
    """Build exactly 48 memories and 100 labeled retrieval cases."""
    memories: list[dict[str, Any]] = []
    cases: list[dict[str, Any]] = []

    for index in range(SCENARIO_COUNT):
        number = index + 1
        domain = DOMAINS[index % len(DOMAINS)]
        system_id = f"eval-{domain}-{number:02d}-api"
        dependency_id = f"eval-{domain}-{number:02d}-store"
        symptom = SYMPTOMS[index % len(SYMPTOMS)]
        cause = CAUSES[(index * 3) % len(CAUSES)]
        resolution = RESOLUTIONS[(index * 3) % len(RESOLUTIONS)]
        failure_id = _stable_id("failure", number)
        resolution_id = _stable_id("resolution", number)

        memories.extend(
            [
                {
                    "memoryId": failure_id,
                    "memoryType": "failure_pattern",
                    "title": f"{system_id} failure pattern: {symptom}",
                    "summary": (
                        f"{system_id} previously showed {symptom} when {dependency_id} experienced {cause}. "
                        f"The dependency should be checked before changing application behavior."
                    ),
                    "details": {
                        "incidentClass": f"{domain}_availability",
                        "likelyCause": cause,
                        "observedSignals": symptom,
                        "dependencyPath": [dependency_id, system_id],
                    },
                    "systemIds": [system_id, dependency_id],
                    "chunkText": (
                        f"Prior incident for {system_id}: {symptom}. The likely cause was {cause} in "
                        f"{dependency_id}. Dependency path: {dependency_id} to {system_id}."
                    ),
                },
                {
                    "memoryId": resolution_id,
                    "memoryType": "resolution_note",
                    "title": f"{system_id} resolution: {symptom}",
                    "summary": f"The {system_id} incident with {symptom} was resolved by {resolution}.",
                    "details": {
                        "incidentClass": f"{domain}_availability",
                        "resolution": resolution,
                        "likelyCause": cause,
                        "dependencyPath": [dependency_id, system_id],
                    },
                    "systemIds": [system_id, dependency_id],
                    "chunkText": (
                        f"Resolution note for {system_id}: {resolution}. This addressed {symptom} caused by "
                        f"{cause} in {dependency_id}."
                    ),
                },
            ]
        )

        positive_cases = [
            (
                "symptom_paraphrase",
                f"Have we seen {symptom} on {system_id} before?",
                "failure_pattern",
                [failure_id],
            ),
            (
                "cause_lookup",
                f"What prior issue linked {system_id} to {cause} in {dependency_id}?",
                "failure_pattern",
                [failure_id],
            ),
            (
                "resolution_lookup",
                f"How did we resolve the {system_id} incident with {symptom}?",
                "resolution_note",
                [resolution_id],
            ),
            (
                "prior_incident",
                f"Recall the previous {domain} incident involving {system_id}, {dependency_id}, and {symptom}.",
                "",
                [failure_id, resolution_id],
            ),
            (
                "dependency_path",
                f"Find the remembered dependency failure from {dependency_id} to {system_id} that produced {symptom}.",
                "failure_pattern",
                [failure_id],
            ),
        ]
        for variant, (category, query, memory_type, expected_ids) in enumerate(positive_cases, start=1):
            cases.append(
                {
                    "caseId": f"positive-{number:03d}-{variant}",
                    "query": query,
                    "category": category,
                    "memoryType": memory_type,
                    "systemIds": [system_id],
                    "expectedMemoryIds": expected_ids,
                    "expectedEmpty": False,
                }
            )

        memories.append(
            {
                "memoryId": _stable_id("distractor", number),
                "memoryType": "investigation_summary",
                "title": f"{system_id} dashboard color refresh",
                "summary": (
                    f"A cosmetic dashboard palette update for {system_id} changed chart colors. "
                    "It had no availability, latency, dependency, or customer impact."
                ),
                "details": {"incidentClass": "cosmetic_change", "observedSignals": "chart color change"},
                "systemIds": [system_id],
                "chunkText": f"Cosmetic UI-only palette change for {system_id}; no operational impact.",
            }
        )

    for index in range(20):
        number = index + 1
        with_filter = index < 10
        unseen_system = f"eval-unseen-{number:03d}-service"
        cases.append(
            {
                "caseId": f"negative-{number:03d}",
                "query": (
                    f"Find a remembered incident for {unseen_system} involving quantum sensor calibration "
                    f"code QSC-{number:03d}."
                ),
                "category": "negative_filtered" if with_filter else "negative_unfiltered",
                "memoryType": "",
                "systemIds": [unseen_system] if with_filter else [],
                "expectedMemoryIds": [],
                "expectedEmpty": True,
            }
        )

    fixture = {"memories": memories, "cases": cases}
    validate_retrieval_fixture(fixture)
    return fixture


def validate_retrieval_fixture(fixture: dict[str, Any]) -> None:
    """Reject malformed fixtures before any database or model call occurs."""
    memories = fixture.get("memories") if isinstance(fixture, dict) else None
    cases = fixture.get("cases") if isinstance(fixture, dict) else None
    if not isinstance(memories, list) or len(memories) != 48:
        raise ValueError("Retrieval fixture must contain exactly 48 memories.")
    if not isinstance(cases, list) or len(cases) != 100:
        raise ValueError("Retrieval fixture must contain exactly 100 cases.")

    memory_ids = [str(item.get("memoryId") or "") for item in memories if isinstance(item, dict)]
    case_ids = [str(item.get("caseId") or "") for item in cases if isinstance(item, dict)]
    if len(set(memory_ids)) != len(memory_ids) or not all(memory_ids):
        raise ValueError("Retrieval memory IDs must be present and unique.")
    if len(set(case_ids)) != len(case_ids) or not all(case_ids):
        raise ValueError("Retrieval case IDs must be present and unique.")

    positive = [case for case in cases if not case.get("expectedEmpty")]
    negative = [case for case in cases if case.get("expectedEmpty")]
    if len(positive) != 80 or len(negative) != 20:
        raise ValueError("Retrieval fixture must contain 80 positive and 20 negative cases.")
    known_ids = set(memory_ids)
    for case in cases:
        expected = case.get("expectedMemoryIds")
        if not isinstance(expected, list):
            raise ValueError(f"Case {case.get('caseId')} must define expectedMemoryIds.")
        unknown = set(str(item) for item in expected) - known_ids
        if unknown:
            raise ValueError(f"Case {case.get('caseId')} references unknown memory IDs: {sorted(unknown)}")
        if bool(case.get("expectedEmpty")) != (len(expected) == 0):
            raise ValueError(f"Case {case.get('caseId')} has inconsistent expectedEmpty metadata.")
