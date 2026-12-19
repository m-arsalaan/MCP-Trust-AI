
from ai_engine.uncertainty import UncertaintyAnalyzer


def test_blocked_action_is_suspicious():
    analyzer = UncertaintyAnalyzer()

    events = [
        (1, "time", "authorization", "read_simulated_file", "{}", "blocked", "{}")
    ]

    result = analyzer.analyze(events)

    assert result["verdict"] == "suspicious_activity"
    assert result["confidence"] == 0.65


def test_missing_evidence_is_inconclusive():
    analyzer = UncertaintyAnalyzer()

    result = analyzer.analyze([])

    assert result["verdict"] == "inconclusive"
    assert result["confidence"] == 0.0


def test_execution_without_authorization_is_inconclusive():
    analyzer = UncertaintyAnalyzer()

    events = [
        (1, "time", "tool_execution", "calendar_events", "{}", "executed", "{}")
    ]

    result = analyzer.analyze(events)

    assert result["verdict"] == "inconclusive"


def test_authorized_execution_has_no_detected_violation():
    analyzer = UncertaintyAnalyzer()

    events = [
        (1, "time", "authorization", "calendar_events", "{}", "allowed", "{}"),
        (2, "time", "tool_execution", "calendar_events", "{}", "executed", "{}")
    ]

    result = analyzer.analyze(events)

    assert result["verdict"] == "no_violation_detected"
    assert result["confidence"] == 0.6
