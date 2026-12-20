# Add HTTP request body budget validation and bounded ASGI buffering

Ten operations:
- `validate_body_budget`
- `content_length`
- `declared_body_fits`
- `remaining_body_bytes`
- `body_budget_report`
- `collect_body`
- `replay_body`
- `require_body_length`
- `read_checked_body`
- `StrictRequestSizeLimit`

Run `python -m pytest -q tests/test_request_body_budget_contracts_20261217.py`. CI pending.

Opt-in ASGI middleware buffers bodies up to the configured cap. Use upstream timeout and connection limits; this does not replace a reverse proxy.
