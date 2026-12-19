from ai_engine.evidence_gap_analyzer import EvidenceGapAnalyzer


def make_event(
    event_id,
    event_type,
    tool,
    status,
    action_id
):
    return (
        event_id,
        "2026-12-18",
        event_type,
        tool,
        {},
        status,
        {},
        action_id
    )


def test_valid_execution_has_no_gaps():

    analyzer = EvidenceGapAnalyzer()

    events = [
        make_event(1, "validation", "read_file", "passed", "A1"),
        make_event(2, "authorization", "read_file", "allowed", "A1"),
        make_event(3, "tool_execution", "read_file", "executed", "A1")
    ]

    gaps = analyzer.identify_gaps(events)

    assert gaps == []


def test_missing_validation_is_detected():

    analyzer = EvidenceGapAnalyzer()

    events = [
        make_event(1, "authorization", "read_file", "allowed", "A1"),
        make_event(2, "tool_execution", "read_file", "executed", "A1")
    ]

    gaps = analyzer.identify_gaps(events)

    assert any(
        gap["missing_evidence"] == "validation"
        for gap in gaps
    )


def test_missing_authorization_is_detected():

    analyzer = EvidenceGapAnalyzer()

    events = [
        make_event(1, "validation", "read_file", "passed", "A1"),
        make_event(2, "tool_execution", "read_file", "executed", "A1")
    ]

    gaps = analyzer.identify_gaps(events)

    assert any(
        gap["missing_evidence"] == "authorization"
        for gap in gaps
    )


def test_different_tool_evidence_does_not_satisfy_execution():

    analyzer = EvidenceGapAnalyzer()

    events = [
        make_event(1, "validation", "read_file", "passed", "A1"),
        make_event(2, "authorization", "send_email", "allowed", "A1"),
        make_event(3, "tool_execution", "read_file", "executed", "A1")
    ]

    gaps = analyzer.identify_gaps(events)

    assert any(
        gap["missing_evidence"] == "authorization"
        for gap in gaps
    )


def test_different_action_evidence_does_not_satisfy_execution():

    analyzer = EvidenceGapAnalyzer()

    events = [
        make_event(1, "validation", "read_file", "passed", "A2"),
        make_event(2, "authorization", "read_file", "allowed", "A2"),
        make_event(3, "tool_execution", "read_file", "executed", "A1")
    ]

    gaps = analyzer.identify_gaps(events)

    assert len(gaps) == 2


def test_missing_action_id_is_detected():

    analyzer = EvidenceGapAnalyzer()

    events = [
        make_event(1, "tool_execution", "read_file", "executed", None)
    ]

    gaps = analyzer.identify_gaps(events)

    assert any(
        gap["missing_evidence"] == "action_correlation"
        for gap in gaps
    )


def test_confirmation_is_required_when_policy_demands_it():

    analyzer = EvidenceGapAnalyzer()

    events = [
        make_event(1, "validation", "send_email", "passed", "A1"),
        make_event(2, "authorization", "send_email", "allowed", "A1"),
        make_event(3, "tool_execution", "send_email", "executed", "A1")
    ]

    gaps = analyzer.identify_gaps(
        events,
        confirmation_policy=lambda tool: tool == "send_email"
    )

    assert any(
        gap["missing_evidence"] == "confirmation"
        for gap in gaps
    )


def test_duplicate_executions_do_not_duplicate_gaps():

    analyzer = EvidenceGapAnalyzer()

    events = [
        make_event(1, "tool_execution", "read_file", "executed", "A1"),
        make_event(2, "tool_execution", "read_file", "executed", "A1")
    ]

    gaps = analyzer.identify_gaps(events)

    assert len(gaps) == 2