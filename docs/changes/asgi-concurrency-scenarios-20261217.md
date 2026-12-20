# Add bounded ASGI request scenarios and concurrency assertions

Ten operations:
- `validate_paths`
- `validate_concurrency`
- `status_counts`
- `assert_statuses`
- `assert_success`
- `response_report`
- `run_checked`
- `run_repeated`
- `run_waves`
- `run_report`

Run `python -m pytest -q tests/test_asgi_concurrency_scenarios_20261217.py`. CI pending.

In-process tests are not network load tests. Start app lifespan separately when required.
