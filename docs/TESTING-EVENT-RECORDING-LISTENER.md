# Event recording listener for integration tests

Attach to a fresh in-process Events instance for each test. Snapshots isolate mutable payloads. Existing Events has no unregister operation; discard the bus after the test. Use copyable synthetic payloads only.

Run `pytest tests/test_testing_event_recording_listener.py`.
