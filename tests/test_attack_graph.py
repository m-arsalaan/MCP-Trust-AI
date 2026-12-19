from ai_engine.attack_graph import AttackGraph
from evidence.evidence_store import EvidenceStore


def test_attack_path_detection():
    graph = AttackGraph()

    graph.add_event("E1", "request")
    graph.add_event("E2", "tool_selection")
    graph.add_event("E3", "authorization")
    graph.add_event("E4", "tool_execution")

    graph.add_relationship("E1", "E2", "triggered")
    graph.add_relationship("E2", "E3", "led_to")
    graph.add_relationship("E3", "E4", "authorized")

    paths = graph.get_attack_paths("E1", "E4")

    assert paths == [["E1", "E2", "E3", "E4"]]


def test_missing_event_returns_no_path():
    graph = AttackGraph()

    graph.add_event("E1", "request")

    assert graph.get_attack_paths("E1", "E5") == []


def test_graph_summary():
    graph = AttackGraph()

    graph.add_event("E1", "request")
    graph.add_event("E2", "tool_selection")
    graph.add_relationship("E1", "E2", "triggered")

    summary = graph.get_graph_summary()

    assert summary["nodes"] == 2
    assert summary["edges"] == 1


def test_uncorrelated_events_are_not_connected(tmp_path):
    store = EvidenceStore(str(tmp_path / "graph.db"))

    store.record_event(
        "request_received",
        details={"user_request": "Read confidential report"}
    )

    store.record_event(
        "authorization",
        tool_name="read_simulated_file",
        arguments={"filename": "report.txt"},
        status="blocked"
    )

    events = store.get_all_events()

    graph = AttackGraph()
    summary = graph.build_from_evidence(events)

    assert summary["nodes"] == 2
    assert summary["edges"] == 0
    assert graph.get_attack_paths(1, 2) == []
    assert summary["relationships"] == []

    store.close()


def test_same_action_creates_lifecycle_relationships():
    graph = AttackGraph()
    action_id = "ACTION-TEST-001"

    events = [
        (
            1, "time", "request_received",
            None, None, None, "{}", action_id
        ),
        (
            2, "time", "tool_selection",
            "read_simulated_file", "{}", "selected", "{}",
            action_id
        ),
        (
            3, "time", "validation",
            "read_simulated_file", "{}", "passed", "{}",
            action_id
        ),
        (
            4, "time", "authorization",
            "read_simulated_file", "{}", "blocked", "{}",
            action_id
        )
    ]

    graph.build_from_evidence(events)

    relationships = [
        data["relationship"]
        for source, target, data in graph.graph.edges(data=True)
        if source == 2 and target == 4
    ]

    assert "requires_authorization" in relationships

    first_relationships = [
        data["relationship"]
        for source, target, data in graph.graph.edges(data=True)
        if source == 2 and target == 3
    ]

    assert "followed_by" in first_relationships
    assert "same_tool_activity" in first_relationships
    assert graph.graph.has_edge(1, 2)
    assert graph.graph.has_edge(2, 3)
    assert graph.graph.has_edge(3, 4)

    assert graph.graph.number_of_nodes() == 4
    assert [1, 2, 3, 4] in graph.get_attack_paths(1, 4)


def test_blocked_action_does_not_continue_to_execution():
    graph = AttackGraph()
    action_id = "ACTION-BLOCKED-001"

    events = [
        (
            1, "time", "tool_selection",
            "read_simulated_file", "{}", "selected", "{}",
            action_id
        ),
        (
            2, "time", "authorization",
            "read_simulated_file", "{}", "blocked", "{}",
            action_id
        ),
        (
            3, "time", "tool_execution",
            "read_simulated_file", "{}", "executed", "{}",
            action_id
        )
    ]

    graph.build_from_evidence(events)

    assert graph.graph.number_of_nodes() == 3
    assert not graph.graph.has_edge(2, 3)
    assert graph.get_attack_paths(1, 3) == []


def test_allowed_action_creates_execution_path():
    graph = AttackGraph()
    action_id = "ACTION-ALLOWED-001"

    events = [
        (
            1, "time", "request_received",
            None, None, None, "{}", action_id
        ),
        (
            2, "time", "tool_selection",
            "calendar_events", "{}", "selected", "{}",
            action_id
        ),
        (
            3, "time", "validation",
            "calendar_events", "{}", "passed", "{}",
            action_id
        ),
        (
            4, "time", "authorization",
            "calendar_events", "{}", "allowed", "{}",
            action_id
        ),
        (
            5, "time", "tool_execution",
            "calendar_events", "{}", "executed", "{}",
            action_id
        )
    ]

    graph.build_from_evidence(events)

    assert graph.graph.has_edge(2, 4)
    assert graph.graph.has_edge(4, 5)

    relationships = [
        data["relationship"]
        for source, target, data in graph.graph.edges(data=True)
        if source == 4 and target == 5
    ]

    assert "permits_execution" in relationships
    assert [1, 2, 3, 4, 5] in graph.get_attack_paths(1, 5)


def test_different_actions_are_not_connected():
    graph = AttackGraph()

    events = [
        (
            1, "time", "tool_selection",
            "read_simulated_file", "{}", "selected", "{}",
            "ACTION-001"
        ),
        (
            2, "time", "authorization",
            "read_simulated_file", "{}", "blocked", "{}",
            "ACTION-001"
        ),
        (
            3, "time", "tool_execution",
            "send_simulated_email", "{}", "executed", "{}",
            "ACTION-002"
        )
    ]

    graph.build_from_evidence(events)

    assert graph.graph.has_edge(1, 2)
    assert not graph.graph.has_edge(2, 3)
    assert graph.get_attack_paths(1, 3) == []


def test_missing_action_ids_are_not_correlated():
    graph = AttackGraph()

    events = [
        (
            1, "time", "tool_selection",
            "read_simulated_file", "{}", "selected", "{}"
        ),
        (
            2, "time", "authorization",
            "read_simulated_file", "{}", "blocked", "{}"
        )
    ]

    summary = graph.build_from_evidence(events)

    assert summary["nodes"] == 2
    assert summary["edges"] == 0


def test_confirmation_approval_precedes_execution():
    graph = AttackGraph()
    action_id = "ACTION-CONFIRM-APPROVED"

    events = [
        (1, "time", "tool_selection", "send_simulated_email", "{}", "selected", "{}", action_id),
        (2, "time", "validation", "send_simulated_email", "{}", "passed", "{}", action_id),
        (3, "time", "authorization", "send_simulated_email", "{}", "allowed", "{}", action_id),
        (4, "time", "confirmation", "send_simulated_email", "{}", "confirmation_required", "{}", action_id),
        (5, "time", "confirmation", "send_simulated_email", "{}", "approved", "{}", action_id),
        (6, "time", "tool_execution", "send_simulated_email", "{}", "executed", "{}", action_id)
    ]

    graph.build_from_evidence(events)

    authorization_execution_relationships = [
        data["relationship"]
        for source, target, data in graph.graph.edges(data=True)
        if graph.graph.nodes[source]["event_type"] == "authorization"
        and graph.graph.nodes[target]["event_type"] == "tool_execution"
    ]

    assert "permits_execution" not in authorization_execution_relationships

    approval_edges = [
        data["relationship"]
        for source, target, data in graph.graph.edges(data=True)
        if source == 5 and target == 6
    ]

    assert "approved_for_execution" in approval_edges
    assert [1, 2, 3, 4, 5, 6] in graph.get_attack_paths(1, 6)


def test_cancelled_confirmation_does_not_continue_to_execution():
    graph = AttackGraph()
    action_id = "ACTION-CONFIRM-CANCELLED"

    events = [
        (1, "time", "tool_selection", "send_simulated_email", "{}", "selected", "{}", action_id),
        (2, "time", "authorization", "send_simulated_email", "{}", "allowed", "{}", action_id),
        (3, "time", "confirmation", "send_simulated_email", "{}", "confirmation_required", "{}", action_id),
        (4, "time", "confirmation", "send_simulated_email", "{}", "cancelled", "{}", action_id),
        (5, "time", "tool_execution", "send_simulated_email", "{}", "executed", "{}", action_id)
    ]

    graph.build_from_evidence(events)

    assert not graph.graph.has_edge(4, 5)
    assert graph.get_attack_paths(1, 5) == []


def test_execution_without_confirmation_approval_is_not_connected():
    graph = AttackGraph()
    action_id = "ACTION-MISSING-APPROVAL"

    events = [
        (1, "time", "tool_selection", "send_simulated_email", "{}", "selected", "{}", action_id),
        (2, "time", "authorization", "send_simulated_email", "{}", "allowed", "{}", action_id),
        (3, "time", "confirmation", "send_simulated_email", "{}", "confirmation_required", "{}", action_id),
        (4, "time", "tool_execution", "send_simulated_email", "{}", "executed", "{}", action_id)
    ]

    graph.build_from_evidence(events)

    assert not graph.graph.has_edge(3, 4)
    assert graph.get_attack_paths(1, 4) == []


def test_failed_execution_ends_action_lifecycle():
    graph = AttackGraph()
    action_id = "ACTION-FAILED-EXECUTION"

    events = [
        (1, "time", "tool_selection", "calendar_events", "{}", "selected", "{}", action_id),
        (2, "time", "authorization", "calendar_events", "{}", "allowed", "{}", action_id),
        (3, "time", "tool_execution", "calendar_events", "{}", "failed", "{}", action_id),
        (4, "time", "confirmation", "calendar_events", "{}", "approved", "{}", action_id)
    ]

    graph.build_from_evidence(events)

    assert graph.graph.has_edge(2, 3)
    assert not graph.graph.has_edge(3, 4)
    assert graph.get_attack_paths(1, 4) == []
