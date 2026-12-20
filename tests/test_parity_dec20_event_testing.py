from pyweb.event_testing import EventRecorder

def test_recorder_counts_and_isolation():
    recorder = EventRecorder(copy_payload=True)
    recorder.record("created", {"id": 1})
    recorder.record("created", {"id": 2})
    assert recorder.counts() == {"created": 2}
    recorder.since(0)[0].payload["id"] = 9
    recorder.first_named("created").payload["id"] = 8
    recorder.last_named("created").payload["id"] = 7
    assert recorder.payloads("created") == [{"id": 1}, {"id": 2}]
