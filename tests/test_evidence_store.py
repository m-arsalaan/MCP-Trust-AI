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