# Add deployment health endpoint response validation and in-process checks

- `validate_health_path`
- `validate_health_body`
- `expected_health_status`
- `validate_health_headers`
- `inspect_health_response`
- `check_endpoint`
- `health_pair`
- `require_healthy`
- `failed_checks`
- `health_regression`

Test: `python -m pytest -q tests/test_health_response_contract_tests_20261219.py`. CI pending.

These are testing helpers for the existing health routes, not network monitoring. Use test clients and dedicated databases.
