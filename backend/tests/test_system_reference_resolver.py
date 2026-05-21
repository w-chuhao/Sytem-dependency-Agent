from backend.app.services.system_reference_resolver import SystemReferenceResolver


class StubCandidateGraphService:
    def __init__(self, systems):
        self.systems = systems

    def list_system_candidates(self, raw_system_id, limit=40):
        query = raw_system_id.lower().replace(" ", "").replace("-", "").replace("_", "")
        matches = []
        for system_id in self.systems:
            normalized = system_id.lower().replace(" ", "").replace("-", "").replace("_", "")
            if query in normalized or any(token and token in normalized for token in raw_system_id.lower().split()):
                matches.append(system_id)
        return matches[:limit]

    def list_systems(self):
        return self.systems


class NoopModelClient:
    def generate_text(self, _prompt, _purpose="generation"):
        return '{"ranked":[]}'


def make_resolver(systems):
    return SystemReferenceResolver(
        graph_service=StubCandidateGraphService(systems),
        model_client=NoopModelClient(),
    )


def test_resolver_accepts_exact_match_ignoring_case():
    resolver = make_resolver(["AUTH-SVC", "PAYMENTS-SVC"])

    result = resolver.resolve("is auth-svc in the graph?", "auth-svc")

    assert result["status"] == "resolved"
    assert result["resolvedSystemId"] == "AUTH-SVC"


def test_resolver_accepts_separator_only_difference():
    resolver = make_resolver(["AUTH-SVC", "PAYMENTS-SVC"])

    result = resolver.resolve("is auth svc in the graph?", "auth svc")

    assert result["status"] == "resolved"
    assert result["resolvedSystemId"] == "AUTH-SVC"


def test_resolver_accepts_small_typo_only():
    resolver = make_resolver(["AUTH-SVC", "PAYMENTS-SVC"])

    result = resolver.resolve("what is affected by auth sc?", "auth sc")

    assert result["status"] == "resolved"
    assert result["resolvedSystemId"] == "AUTH-SVC"
    assert result["matchReason"] == "Small typo distance 1"


def test_resolver_does_not_auto_resolve_partial_match_to_different_system():
    resolver = make_resolver(["HELIOS_AUTH", "PAYMENTS-SVC"])

    result = resolver.resolve("is auth svc in this database?", "auth svc")

    assert result["status"] == "not_found"
    assert result["resolvedSystemId"] is None
    assert result["closestSystemId"] == "HELIOS_AUTH"
    assert "auth svc" in result["message"]
    assert "HELIOS_AUTH" in result["message"]
