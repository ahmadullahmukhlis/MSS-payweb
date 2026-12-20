# Add bounded JSON payload isolation and synchronous/asynchronous listener adapters

Ten operations:
- `validate_payload_budget`
- `json_snapshot`
- `payload_bytes`
- `isolated_callback`
- `json_isolated_callback`
- `listen_json_isolated`
- `async_isolated_callback`
- `listen_async_isolated`
- `project_payload`
- `listen_projected`

Run `python -m pytest -q tests/test_listener_isolation_contracts_20261217.py`. CI pending.

JSON isolation normalizes values to JSON-compatible types. Byte budget is measured after serialization; callers must bound upstream input. Deep-copy adapters are for trusted objects.
