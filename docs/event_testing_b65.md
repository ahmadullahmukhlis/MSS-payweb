# Add bounded event recording, payload snapshots and exact sequence assertions

Snapshot mode deep-copies trusted test payloads; the record-count budget is not a payload memory limit.

Ten regression cases.

Run `pytest tests/test_event_testing.py tests/test_event_testing_b65.py`.
