# Optimistic component revision validation

Register the returned handler as a Components action with a validated integer revision field. The application must implement an atomic compare-and-swap in apply; a standalone revision check does not prevent races.

Run `pytest tests/test_reactive_component_state_revision.py`.
