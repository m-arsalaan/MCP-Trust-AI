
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

    relationships = [
        data["relationship"]
        for source, target, data in graph.graph.edges(data=True)
        if source == 1 and target == 2
    ]

    assert "followed_by" in relationships
    assert "same_tool_activity" in relationships
    assert "requires_authorization" in relationships

    assert graph.graph.has_edge(2, 3)

    paths = graph.get_attack_paths(1, 3)

    assert paths == [[1, 2, 3]]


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
