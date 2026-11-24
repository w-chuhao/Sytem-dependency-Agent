"""Tests for graph chat memory coordinator behavior."""

from backend.app.services.memory import GraphChatMemoryCoordinator
from types import SimpleNamespace


class StubSessionService:
    """Test double for stub session service scenarios."""
    def __init__(self):
        """Internal helper for initialize the instance."""
        self.events = []
        self.calls = []
        self.state = {"currentGoal": None, "visitedSystemIds": ["OLD-SVC"]}

    def delete_expired_sessions(self):
        """Perform delete expired sessions."""
        self.calls.append("delete_expired_sessions")
        return 1

    def get_or_create_session(self, user_id, session_id=None):
        """Return or create session."""
        self.calls.append("get_or_create_session")
        self.user_id = user_id
        self.requested_session_id = session_id
        return {"id": session_id or "11111111-1111-1111-1111-111111111111", "user_id": user_id}

    def update_title_if_empty(self, session_id, title):
        """Update title if empty."""
        self.calls.append("update_title_if_empty")
        self.title_update = (session_id, title)

    def load_recent_history(self, _session_id, limit=12):
        """Load recent history."""
        return [{"role": "user", "message": "previous question"}]

    def get_state(self, _session_id):
        """Return state."""
        return self.state

    def append_event(self, session_id, event_type, role=None, content=None, payload=None):
        """Perform append event."""
        self.events.append(
            {
                "id": "22222222-2222-2222-2222-222222222222",
                "session_id": session_id,
                "event_type": event_type,
                "role": role,
                "content": content,
                "payload": payload or {},
            }
        )
        return self.events[-1]

    def update_state(self, _session_id, updates):
        """Update state."""
        self.state = updates
        return updates


class StubLongTermMemoryService:
    """Test double for stub long term memory service scenarios."""
    def __init__(self):
        """Internal helper for initialize the instance."""
        self.saved = []
        self.repository = SimpleNamespace(candidate_exists=lambda *a: False)

    def save_many(self, user_id, proposals, source_session_id=None):
        """Perform save many."""
        self.saved.append((user_id, proposals, source_session_id))
        return [
            {
                "type": "long_term_memory",
                "memoryId": "memory-1",
                "memoryType": item["memoryType"],
                "title": item["title"],
                "summary": item["summary"],
                "systemIds": item.get("systemIds", []),
                "confidence": item.get("confidence", 0),
                "evidenceReferences": item.get("evidenceReferences", []),
            }
            for item in proposals
        ]


class StubIngestionPipelineService:
    """Test double for stub ingestion pipeline service scenarios."""
    def __init__(self):
        """Internal helper for initialize the instance."""
        self.queued = []

    def enqueue_many(self, user_id, proposals, source_session_id=None, scope_id="default-team", source_event_ids=None):
        """Perform enqueue many."""
        self.queued.append((user_id, proposals, source_session_id))
        return [
            {
                "type": "long_term_memory_job",
                "jobId": "job-1",
                "status": "queued",
                "stage": "ingestion",
                "memoryType": item["memoryType"],
                "title": item["title"],
                "summary": item["summary"],
                "systemIds": item.get("systemIds", []),
            }
            for item in proposals
        ]


def test_memory_coordinator_prepares_session_context_without_raw_user_event():
    """Verify memory coordinator prepares session context without raw user event."""
    session_service = StubSessionService()
    coordinator = GraphChatMemoryCoordinator(session_service=session_service)

    context = coordinator.prepare(
        " local-user ",
        "11111111-1111-1111-1111-111111111111",
        "What systems are affected by AUTH-SVC?",
    )

    assert context["userId"] == "local-user"
    assert context["sessionId"] == "11111111-1111-1111-1111-111111111111"
    assert "profilePreferences" not in context
    assert session_service.calls[:3] == ["delete_expired_sessions", "get_or_create_session", "update_title_if_empty"]
    assert session_service.title_update == (
        "11111111-1111-1111-1111-111111111111",
        "What systems are affected by AUTH-SVC?",
    )
    assert session_service.events == []


def test_memory_coordinator_finalizes_events_and_state_in_order():
    """Verify memory coordinator finalizes events and state in order."""
    session_service = StubSessionService()
    coordinator = GraphChatMemoryCoordinator(session_service=session_service)
    context = coordinator.prepare("local-user", "", "What systems are affected by AUTH-SVC?")
    response = {
        "status": "ok",
        "intent": "graphToolAgent",
        "message": "Answered via read-only graph agent.",
        "answer": "AUTH-SVC affects PAYMENTS-SVC.",
        "data": ["PAYMENTS-SVC"],
        "aiExplanation": "PAYMENTS-SVC is downstream.",
        "references": [{"type": "system", "id": "AUTH-SVC"}],
        "evidence": [{"tool": "listAffectedSystems"}],
        "toolTrace": [
            {
                "tool": "listAffectedSystems",
                "status": "ok",
                "args": {"systemId": "AUTH-SVC"},
                "result": {"kind": "array", "count": 1},
            }
        ],
    }

    result = coordinator.finalize(context, "What systems are affected by AUTH-SVC?", response)

    assert [event["event_type"] for event in session_service.events] == [
        "user_message",
        "tool_call",
        "state_update",
        "assistant_message",
    ]
    assert session_service.events[0]["content"] == "What systems are affected by AUTH-SVC?"
    assert session_service.events[-1]["payload"]["response"]["data"] == ["PAYMENTS-SVC"]
    assert session_service.events[-1]["payload"]["response"]["aiExplanation"] == "PAYMENTS-SVC is downstream."
    assert result["sessionState"]["currentGoal"] is None
    assert result["sessionState"]["visitedSystemIds"] == ["OLD-SVC", "AUTH-SVC"]
    assert result["sessionState"]["selectedSystems"] == ["AUTH-SVC"]
    assert result["sessionState"]["lastToolResults"][0]["tool"] == "listAffectedSystems"
    assert result["memoryReferences"] == []


def test_memory_coordinator_preserves_transcript_without_duplicate_memory_events():
    """Verify memory coordinator preserves transcript without duplicate memory events."""
    session_service = StubSessionService()
    coordinator = GraphChatMemoryCoordinator(session_service=session_service)
    context = coordinator.prepare("local-user", "", "Keep answers short")
    response = {
        "status": "ok",
        "intent": "genericChat",
        "message": "Answered without graph tool execution.",
        "answer": "I will keep it short for this session.",
        "toolTrace": [],
    }

    result = coordinator.finalize(context, "Keep answers short", response)

    assert [event["event_type"] for event in session_service.events] == [
        "user_message",
        "state_update",
        "assistant_message",
    ]
    assert session_service.events[0]["payload"] == {"message": "Keep answers short"}
    assert session_service.events[-1]["payload"]["response"]["answer"] == "I will keep it short for this session."
    assert result["sessionState"]["sessionPreferences"]["detailLevel"] is None


def test_memory_coordinator_applies_validated_memory_proposal():
    """Verify memory coordinator applies validated memory proposal."""
    session_service = StubSessionService()
    coordinator = GraphChatMemoryCoordinator(session_service=session_service)
    context = coordinator.prepare("local-user", "", "hello")
    response = {
        "status": "ok",
        "intent": "graphToolAgent",
        "message": "Answered via read-only graph agent.",
        "answer": "Ready.",
        "toolTrace": [
            {
                "tool": "proposeSessionMemoryUpdate",
                "status": "ok",
                "args": {"memoryType": "session_goal"},
                "result": {"status": "proposed"},
            }
        ],
        "memoryProposals": [
            {
                "conversationType": "graph_task",
                "memoryType": "session_goal",
                "text": "Find downstream impact for AUTH-SVC.",
                "confidence": 0.9,
                "entities": {"direction": "downstream"},
            }
        ],
    }

    result = coordinator.finalize(context, "hello", response)

    assert result["sessionState"]["currentGoal"] == "Find downstream impact for AUTH-SVC."


def test_memory_coordinator_rejects_low_information_memory_proposal():
    """Verify memory coordinator rejects low information memory proposal."""
    session_service = StubSessionService()
    coordinator = GraphChatMemoryCoordinator(session_service=session_service)
    context = coordinator.prepare("local-user", "", "hello")
    response = {
        "status": "ok",
        "intent": "graphToolAgent",
        "message": "Answered via read-only graph agent.",
        "answer": "Hello.",
        "toolTrace": [
            {
                "tool": "proposeSessionMemoryUpdate",
                "status": "ok",
                "args": {"memoryType": "session_goal"},
                "result": {"status": "proposed"},
            }
        ],
        "memoryProposals": [
            {
                "conversationType": "small_talk",
                "memoryType": "session_goal",
                "text": "hello",
                "confidence": 0.95,
            }
        ],
    }

    result = coordinator.finalize(context, "hello", response)

    assert result["sessionState"]["currentGoal"] is None


def test_memory_coordinator_persists_validated_long_term_memory_proposal():
    """Verify memory coordinator persists validated long term memory proposal."""
    session_service = StubSessionService()
    long_term_memory_service = StubLongTermMemoryService()
    pipeline_service = StubIngestionPipelineService()
    coordinator = GraphChatMemoryCoordinator(
        session_service=session_service,
        long_term_memory_service=long_term_memory_service,
        ingestion_pipeline_service=pipeline_service,
    )
    context = coordinator.prepare("local-user", "", "PAY recovered after rollback")
    response = {
        "status": "ok",
        "intent": "graphToolAgent",
        "message": "Answered via read-only graph agent.",
        "answer": "payment-api 504s affected checkout-api.",
        "toolTrace": [
            {
                "tool": "proposeLongTermMemory",
                "status": "ok",
                "args": {"memoryType": "resolution_note"},
                "result": {"status": "proposed"},
            }
        ],
        "longTermMemoryProposals": [
            {
                "memoryType": "resolution_note",
                "title": "Checkout timeout after payment-api 504s",
                "summary": "Checkout timeout incidents can follow payment-api 504 spikes.",
                "confidence": 0.9,
                "systemIds": ["checkout-api", "payment-api"],
                "details": {"admission": {"candidateKind": "undocumented_outcome", "userStatement": "PAY recovered after rollback", "reportedOutcome": "PAY recovered", "action": "rollback", "noveltyRationale": "Not yet documented", "conditions": "User-reported outcome", "cases": []}},
            }
        ],
    }

    result = coordinator.finalize(context, "PAY recovered after rollback", response)

    queued = pipeline_service.queued[0]
    assert queued[0] == "local-user"
    assert queued[2] == "11111111-1111-1111-1111-111111111111"
    assert queued[1][0]["memoryType"] == "resolution_note"
    assert result["memoryReferences"][-1]["type"] == "long_term_memory_job"
    assert result["memoryWriteResults"] == [
        {
            "type": "long_term_memory",
            "accepted": True,
            "reason": "",
            "memoryType": "resolution_note",
            "title": "Checkout timeout after payment-api 504s",
            "jobId": "job-1",
            "status": "queued",
            "stage": "ingestion",
            "systemIds": ["checkout-api", "payment-api"],
        }
    ]
    assert session_service.events[-1]["payload"]["response"]["memoryWriteResults"] == result["memoryWriteResults"]


def test_memory_coordinator_reports_rejected_long_term_memory_proposal():
    """Verify memory coordinator reports rejected long term memory proposal."""
    session_service = StubSessionService()
    pipeline_service = StubIngestionPipelineService()
    coordinator = GraphChatMemoryCoordinator(
        session_service=session_service,
        ingestion_pipeline_service=pipeline_service,
    )
    context = coordinator.prepare("local-user", "", "Remember this auth-app resolution.")
    response = {
        "status": "ok",
        "intent": "graphToolAgent",
        "message": "Answered via read-only graph agent.",
        "answer": "The resolution note has been proposed.",
        "toolTrace": [
            {
                "tool": "proposeLongTermMemory",
                "status": "ok",
                "args": {"memoryType": "resolution_note"},
                "result": {"status": "proposed"},
            }
        ],
        "longTermMemoryProposals": [
            {
                "memoryType": "resolution_note",
                "title": "Resolution of auth-app incident",
                "summary": "",
                "confidence": 0.9,
                "systemIds": ["auth-app"],
            }
        ],
    }

    result = coordinator.finalize(context, "Remember this auth-app resolution.", response)

    assert pipeline_service.queued == [("local-user", [], "11111111-1111-1111-1111-111111111111")]
    assert result["memoryReferences"] == []
    assert result["memoryWriteResults"] == [
        {
            "type": "long_term_memory",
            "accepted": False,
            "reason": "Long-term memory requires title and summary.",
            "memoryType": "resolution_note",
            "title": "Resolution of auth-app incident",
        }
    ]
    assert session_service.events[-1]["payload"]["response"]["memoryWriteResults"] == result["memoryWriteResults"]


def test_open_session_does_not_read_prior_context():
    session_service = StubSessionService()
    reads = []
    session_service.get_state = lambda *_: reads.append("state") or session_service.state
    session_service.load_recent_history = lambda *_: reads.append("history") or []
    coordinator = GraphChatMemoryCoordinator(
        session_service=session_service,
        ingestion_pipeline_service=StubIngestionPipelineService(),
    )
    context = coordinator.open_session("local-user", "session-1", "A standalone question")
    assert reads == []
    assert "sessionState" not in context
    assert "history" not in context

    result = coordinator.finalize(context, "hello", {"intent": "genericChat", "answer": "Hello"})

    assert reads == ["state"]  # Persistence merge only, after the answer.
    assert result["sessionState"]["visitedSystemIds"] == ["OLD-SVC"]


def test_memory_notes_do_not_evict_recent_conversation():
    session_service = StubSessionService()
    session_service.state["recentContext"] = [f"Selected system: SVC-{i}." for i in range(6)]
    coordinator = GraphChatMemoryCoordinator(session_service=session_service)

    context = coordinator.prepare("local-user", "", "Save the resolution we discussed")

    assert len(context["history"]) == 7
    assert context["history"][-1]["message"] == "previous question"
    assert len([turn for turn in context["history"] if turn["intent"] == "sessionMemory"]) == 6
