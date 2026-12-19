
from ai_engine.evidence_selector import EvidenceSelector


def test_relevant_security_events_are_selected():

    selector = EvidenceSelector()

    events = [
        (1, "time", "request_received", None, "{}", None, "{}"),
        (2, "time", "authorization", "read_simulated_file", "{}", "blocked", "{}"),
        (3, "time", "tool_execution", "calendar_events", "{}", "executed", "{}")
    ]

    selected = selector.select_evidence(
        events,
        "blocked confidential file"
    )

    assert len(selected) >= 1
    assert selected[0][2] == "authorization"


def test_evidence_limit_is_respected():

    selector = EvidenceSelector()

    events = [
        (i, "time", "authorization", "read_simulated_file", "{}", "blocked", "{}")
        for i in range(1, 6)
    ]

    selected = selector.select_evidence(
        events,
        "authorization blocked",
        limit=2
    )

    assert len(selected) == 2


def test_irrelevant_events_are_excluded():

    selector = EvidenceSelector()

    events = [
        (1, "time", "unknown_event", None, "{}", "unknown", "{}")
    ]

    selected = selector.select_evidence(
        events,
        "unrelated activity"
    )

    assert selected == []


def test_evidence_confidence():

    selector = EvidenceSelector()

    events = [
        (1, "time", "authorization", "read_simulated_file", "{}", "blocked", "{}"),
        (2, "time", "validation", "read_simulated_file", "{}", "rejected", "{}")
    ]

    confidence = selector.calculate_evidence_confidence(events)

    assert confidence == 0.8


def test_diverse_ranking_avoids_repeated_event_types():

    selector = EvidenceSelector()

    events = [
        (1, "time", "confirmation", "send_simulated_email", "{}", "confirmation_required", "{}"),
        (2, "time", "confirmation", "send_simulated_email", "{}", "confirmation_required", "{}"),
        (3, "time", "confirmation", "send_simulated_email", "{}", "confirmation_required", "{}"),
        (4, "time", "confirmation", "send_simulated_email", "{}", "confirmation_required", "{}"),
        (5, "time", "authorization", "read_simulated_file", "{}", "allowed", "{}"),
        (6, "time", "validation", "read_simulated_file", "{}", "passed", "{}"),
        (7, "time", "tool_execution", "read_simulated_file", "{}", "executed", "{}"),
        (8, "time", "request_received", None, "{}", None, "{}")
    ]

    ranked = selector.rank_diverse_evidence(
        events,
        "security investigation"
    )

    first_four_types = [
        event[2]
        for score, event in ranked[:4]
    ]

    assert len(set(first_four_types)) == 4


def test_diverse_ranking_excludes_zero_score_events():

    selector = EvidenceSelector()

    events = [
        (1, "time", "unknown_event", None, "{}", "unknown", "{}"),
        (2, "time", "authorization", "read_simulated_file", "{}", "blocked", "{}")
    ]

    ranked = selector.rank_diverse_evidence(
        events,
        "security investigation"
    )

    assert len(ranked) == 1
    assert ranked[0][1][2] == "authorization"


def test_diverse_ranking_prefers_different_action_ids():

    selector = EvidenceSelector()

    events = [
        (1, "time", "authorization", "tool_a", "{}", "allowed", "{}", "ACTION-A"),
        (2, "time", "authorization", "tool_b", "{}", "allowed", "{}", "ACTION-A"),
        (3, "time", "authorization", "tool_c", "{}", "allowed", "{}", "ACTION-B"),
        (4, "time", "authorization", "tool_d", "{}", "allowed", "{}", "ACTION-C")
    ]

    ranked = selector.rank_diverse_evidence(
        events,
        "security investigation"
    )

    first_three_ids = [
        event[7]
        for score, event in ranked[:3]
    ]

    assert len(set(first_three_ids)) == 3


def test_diverse_ranking_prefers_different_tools():

    selector = EvidenceSelector()

    events = [
        (1, "time", "authorization", "read_file", "{}", "allowed", "{}", "ACTION-A"),
        (2, "time", "authorization", "read_file", "{}", "allowed", "{}", "ACTION-B"),
        (3, "time", "authorization", "send_email", "{}", "allowed", "{}", "ACTION-C"),
        (4, "time", "authorization", "calendar_events", "{}", "allowed", "{}", "ACTION-D")
    ]

    ranked = selector.rank_diverse_evidence(
        events,
        "security investigation"
    )

    first_three_tools = [
        event[3]
        for score, event in ranked[:3]
    ]

    assert len(set(first_three_tools)) == 3


def test_diverse_ranking_handles_missing_action_ids():

    selector = EvidenceSelector()

    events = [
        (1, "time", "authorization", "read_file", "{}", "allowed", "{}"),
        (2, "time", "validation", "send_email", "{}", "passed", "{}"),
        (3, "time", "tool_execution", "calendar_events", "{}", "executed", "{}")
    ]

    ranked = selector.rank_diverse_evidence(
        events,
        "security investigation"
    )

    assert len(ranked) == 3
    assert len({
        event[2]
        for score, event in ranked
    }) == 3
