"""Benchmark cases for long-term memory retrieval evaluation."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class RetrievalBenchmarkCase:
    """One judged query and the memories expected from retrieval."""

    query_id: str
    query: str
    expected_titles: list[str] = field(default_factory=list)
    expected_memory_ids: list[str] = field(default_factory=list)
    acceptable_titles: list[str] = field(default_factory=list)
    irrelevant_titles: list[str] = field(default_factory=list)
    system_ids: list[str] = field(default_factory=list)
    memory_type: str = ""
    limit: int = 5
    notes: str = ""


DEFAULT_RETRIEVAL_BENCHMARKS = [
    RetrievalBenchmarkCase(
        query_id="q_payment_latency_general",
        query="Have we seen payment app slowdowns before?",
        expected_titles=[
            "Payment app latency correlation with payment gateway",
            "Payment app confirmation delays: DB pool vs Gateway latency",
        ],
        acceptable_titles=["Payment gateway timeout induced transaction failure"],
        irrelevant_titles=[
            "Billing app invoice delays linked to billing db latency",
            "Customer app login recovery via auth app restart",
        ],
        system_ids=["payment-app"],
        notes="General payment-app slowdown query should retrieve both gateway and DB-pool memories.",
    ),
    RetrievalBenchmarkCase(
        query_id="q_payment_gateway_timeout",
        query="Do we have any past pattern where payment gateway timeouts caused payment app failures?",
        expected_titles=["Payment gateway timeout induced transaction failure"],
        acceptable_titles=["Payment app latency correlation with payment gateway"],
        irrelevant_titles=["Payment app confirmation delays: DB pool vs Gateway latency"],
        system_ids=["payment-app", "payment-gateway"],
        memory_type="failure_pattern",
        notes="Timeout wording should rank the gateway-timeout pattern ahead of broader payment memories.",
    ),
    RetrievalBenchmarkCase(
        query_id="q_payment_db_pool",
        query="Have payment app confirmation delays ever been caused by database connection pool exhaustion instead of the gateway?",
        expected_titles=["Payment app confirmation delays: DB pool vs Gateway latency"],
        acceptable_titles=["Payment app latency correlation with payment gateway"],
        irrelevant_titles=["Payment gateway timeout induced transaction failure"],
        system_ids=["payment-app"],
        notes="Tests same-system, similar symptom, different cause retrieval.",
    ),
    RetrievalBenchmarkCase(
        query_id="q_billing_invoice_delay",
        query="What do we remember about billing app invoice delays?",
        expected_titles=["Billing app invoice delays linked to billing db latency"],
        irrelevant_titles=[
            "Payment app latency correlation with payment gateway",
            "Pricing app stale data due to database replication lag",
        ],
        system_ids=["billing-app", "billing-db"],
        memory_type="investigation_summary",
        notes="Single-memory target for billing-specific symptoms.",
    ),
    RetrievalBenchmarkCase(
        query_id="q_pricing_stale_data",
        query="Have we seen stale prices before in the pricing app?",
        expected_titles=["Pricing app stale data due to database replication lag"],
        irrelevant_titles=[
            "Billing app invoice delays linked to billing db latency",
            "Payment app confirmation delays: DB pool vs Gateway latency",
        ],
        system_ids=["pricing-app", "pricing-db"],
        memory_type="failure_pattern",
        notes="Tests stale-data wording and pricing-db replication-lag recall.",
    ),
    RetrievalBenchmarkCase(
        query_id="q_customer_login_resolution",
        query="Do we have any previous fix for customer app login and session check failures?",
        expected_titles=["Customer app login recovery via auth app restart"],
        irrelevant_titles=[
            "Pricing app stale data due to database replication lag",
            "Payment gateway timeout induced transaction failure",
        ],
        system_ids=["customer-app", "auth-app"],
        memory_type="resolution_note",
        notes="Tests resolution-note retrieval instead of failure-pattern retrieval.",
    ),
    RetrievalBenchmarkCase(
        query_id="q_payment_root_cause_compare",
        query="Was payment app slowdown always due to payment gateway issues?",
        expected_titles=[
            "Payment app latency correlation with payment gateway",
            "Payment app confirmation delays: DB pool vs Gateway latency",
        ],
        acceptable_titles=["Payment gateway timeout induced transaction failure"],
        irrelevant_titles=["Customer app login recovery via auth app restart"],
        system_ids=["payment-app"],
        notes="Tests whether retrieval surfaces contrasting historical explanations for one system.",
    ),
]
