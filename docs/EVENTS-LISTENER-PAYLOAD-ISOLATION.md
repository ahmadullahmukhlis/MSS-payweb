# Isolated event listener payload adapter

Use for trusted synchronous listeners that need a private copy of mutable event data. Copying requires supported objects and may be expensive. Other ordinary listeners can still mutate the original event; isolate every listener when that property is required.

Run `pytest tests/test_events_listener_payload_isolation.py`.
