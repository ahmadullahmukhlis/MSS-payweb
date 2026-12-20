# Add bounded read-only sandbox fixture checks and redacted results

- `validate_fixture`
- `validate_fixtures`
- `validate_check_result`
- `check_fixture`
- `fixture_result`
- `run_fixtures`
- `suite_report`
- `require_suite`
- `sandbox_suite`
- `fixture_inventory`

Test: `python -m pytest -q tests/test_sandbox_readonly_contract_suite_20261219.py`. CI pending.

Only test-mode keys; no payment creation or modification. Injected clients must be trusted. Tests use mocked service data, not live provider calls.
