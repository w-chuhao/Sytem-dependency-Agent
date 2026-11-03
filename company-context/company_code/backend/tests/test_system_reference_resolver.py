"""Tests for system reference resolver behavior."""

from backend.app.services.graph import SystemReferenceResolver


class StubCandidateGraphService:
    """Test double for stub candidate graph service scenarios."""
    def __init__(self, systems):
        """Internal helper for initialize the instance."""
        self.systems = systems

    def list_system_candidates(self, raw_system_id, limit=40):
        """Return system candidates."""
        query = raw_system_id.lower().replace(" ", "").replace("-", "").replace("_", "")
        matches = []
        for system_id in self.systems:
            normalized = system_id.lower().replace(" ", "").replace("-", "").replace("_", "")
            if query in normalized or any(token and token in normalized for token in raw_system_id.lower().split()):
                matches.append(system_id)
        return matches[:limit]

    def list_systems(self):
        """Return systems."""
        return self.systems


class NoopModelClient:
    """Test double for noop model client scenarios."""
    def generate_text(self, _prompt, _purpose="generation"):
        """Perform generate text."""
        return '{"ranked":[]}'


def make_resolver(systems):
    """Perform make resolver."""
    return SystemReferenceResolver(
        graph_service=StubCandidateGraphService(systems),
        model_client=NoopModelClient(),
    )


def test_resolver_accepts_exact_match_ignoring_case():
    """Verify resolver accepts exact match ignoring case."""
    resolver = make_resolver(["AUTH-SVC", "PAYMENTS-SVC"])

    result = resolver.resolve("is auth-svc in the graph?", "auth-svc")

    assert result["status"] == "resolved"
    assert result["resolvedSystemId"] == "AUTH-SVC"


def test_resolver_accepts_separator_only_difference():
    """Verify resolver accepts separator only difference."""
    resolver = make_resolver(["AUTH-SVC", "PAYMENTS-SVC"])

    result = resolver.resolve("is auth svc in the graph?", "auth svc")

    assert result["status"] == "resolved"
    assert result["resolvedSystemId"] == "AUTH-SVC"


def test_resolver_accepts_small_typo_only():
    """Verify resolver accepts small typo only."""
    resolver = make_resolver(["AUTH-SVC", "PAYMENTS-SVC"])

    result = resolver.resolve("what is affected by auth sc?", "auth sc")

    assert result["status"] == "resolved"
    assert result["resolvedSystemId"] == "AUTH-SVC"
    assert result["matchReason"] == "Small typo distance 1"


def test_resolver_does_not_auto_resolve_partial_match_to_different_system():
    """Verify resolver does not auto resolve partial match to different system."""
    resolver = make_resolver(["HELIOS_AUTH", "PAYMENTS-SVC"])

    result = resolver.resolve("is auth svc in this database?", "auth svc")

    assert result["status"] == "not_found"
    assert result["resolvedSystemId"] is None
    assert result["closestSystemId"] == "HELIOS_AUTH"
    assert "auth svc" in result["message"]
    assert "HELIOS_AUTH" in result["message"]


class CanonicalNameGraphService(StubCandidateGraphService):
    def list_system_records(self):
        return [
            {"systemId": "payment-app", "name": "Payment Application", "systemType": "Internal"},
            {"systemId": "order-app", "name": "Order Application", "systemType": "Internal"},
        ]


def test_resolver_accepts_canonical_node_name():
    resolver = SystemReferenceResolver(
        graph_service=CanonicalNameGraphService(["payment-app", "order-app"]),
        model_client=NoopModelClient(),
    )
    result = resolver.resolve("show payment application", "Payment Application")
    assert result["status"] == "resolved"
    assert result["resolvedSystemId"] == "payment-app"


def test_resolver_accepts_unique_canonical_name_typo():
    resolver = SystemReferenceResolver(
        graph_service=CanonicalNameGraphService(["payment-app", "order-app"]),
        model_client=NoopModelClient(),
    )
    result = resolver.resolve("show paymant application", "Paymant Application")
    assert result["status"] == "resolved"
    assert result["resolvedSystemId"] == "payment-app"
