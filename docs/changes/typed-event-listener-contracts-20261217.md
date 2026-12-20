# Add strict typed event validation and sync/async listener adapters

Ten operations:
- `validate_schema`
- `validate_payload`
- `dump_payload`
- `validate_batch`
- `typed_callback`
- `listen_strict`
- `async_typed_callback`
- `listen_async_validated`
- `schema_fields`
- `required_fields`

Run `python -m pytest -q tests/test_typed_event_listener_contracts_20261217.py`. CI pending.

Strict validation follows the model's own field and extra-field settings. These helpers do not authorize the event.
