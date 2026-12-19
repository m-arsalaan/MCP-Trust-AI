
from ai_engine.security_analyzer import SecurityAnalyzer


class MockEvidenceStore:

    def __init__(self, events):
        self.events = events
        self.requested_action_ids = []

    def get_events_by_action_id(self, action_id):
        self.requested_action_ids.append(action_id)

        return [
            event for event in self.events
            if event[7] == action_id
        ]


def test_integrated_security_analysis():

    analyzer = SecurityAnalyzer()

    events = [
        (1, "time", "request_received", None, "{}", None, "{}", "A001"),
        (2, "time", "tool_selection", "read_simulated_file", "{}", "selected", "{}", "A001"),
        (3, "time", "authorization", "read_simulated_file", "{}", "blocked", "{}", "A001")
    ]

    result = analyzer.analyze(
        events,
        "blocked confidential file"
    )

    assert result["verdict"] == "suspicious_activity"
    assert result["selected_evidence_count"] >= 1
    assert result["graph"]["nodes"] >= 1
    assert result["confidence"] > 0


def test_empty_evidence_returns_inconclusive():

    analyzer = SecurityAnalyzer()

    result = analyzer.analyze([], "security violation")

    assert result["verdict"] == "inconclusive"
    assert result["confidence"] == 0.0
    assert result["selected_evidence_count"] == 0


def test_adaptive_retrieval_recovers_missing_authorization():

    action_id = "ACTION001"

    execution_event = (
        1,
        "time",
        "tool_execution",
        "read_simulated_file",
        '{"filename": "public.txt"}',
        "executed",
        "{}",
        action_id
    )

    authorization_event = (
        2,
        "time",
        "authorization",
        "read_simulated_file",
        '{"filename": "public.txt"}',
        "allowed",
        "{}",
        action_id
    )

    store = MockEvidenceStore([authorization_event])

    analyzer = SecurityAnalyzer(evidence_store=store)

    result = analyzer.analyze(
        [execution_event],
        "tool execution",
        evidence_limit=2
    )

    selected_types = [
        event[2] for event in result["selected_events"]
    ]

    assert "tool_execution" in selected_types
    assert "authorization" in selected_types

    assert result["acquired_evidence_count"] >= 1
    assert len(result["acquisition_rounds"]) >= 1
    assert store.requested_action_ids == [action_id]
    assert result["selected_evidence_count"] <= 2
