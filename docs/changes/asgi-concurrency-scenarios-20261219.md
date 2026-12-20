# Add bounded concurrent ASGI request scenarios and assertions

- `validate_concurrency`
- `validate_path`
- `prepare_requests`
- `execute_scenarios`
- `status_counts`
- `require_statuses`
- `response_jsons`
- `require_header`
- `request_report`
- `assert_concurrent_success`

Test: `python -m pytest -q tests/test_asgi_concurrency_scenarios_20261219.py`. CI pending.

In-process ASGI tests do not prove network performance. Does not start lifespan automatically; use a dedicated test application.
