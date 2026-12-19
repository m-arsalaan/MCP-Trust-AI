from evidence.evidence_store import EvidenceStore


def test_evidence_persists_after_reopening(tmp_path):
    database = tmp_path / "evidence.db"

    store = EvidenceStore(str(database))
    store.record_event(
        event_type="test_event",
        tool_name="calendar_events",
        status="executed"
    )
    store.close()

    store = EvidenceStore(str(database))
    events = store.get_all_events()
    store.close()

    assert len(events) == 1
    assert events[0][2] == "test_event"
    assert events[0][3] == "calendar_events"
    assert events[0][5] == "executed"

def test_get_events_by_type(tmp_path):
    store = EvidenceStore(str(tmp_path / "targeted.db"))

    store.record_event(
        "authorization",
        tool_name="read_file",
        status="blocked"
    )

    store.record_event(
        "tool_execution",
        tool_name="send_email",
        status="executed"
    )

    store.record_event(
        "request_received"
    )

    events = store.get_events_by_type([
        "authorization",
        "tool_execution"
    ])

    event_types = [event[2] for event in events]

    assert len(events) == 2
    assert "authorization" in event_types
    assert "tool_execution" in event_types
    assert "request_received" not in event_types

    store.close()