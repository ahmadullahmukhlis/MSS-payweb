# Add controlled storage failure scenarios and inspection

Ten operations:
- `supported_operations`
- `failing_operations`
- `fails_on`
- `with_failures`
- `without_failures`
- `healthy`
- `replace_failures`
- `temporary_failures`
- `assert_failure`
- `assert_available`

Run `python -m pytest -q tests/test_storage_fault_scenarios_20261217.py`. CI pending.
Temporary failure scopes are intended for single-threaded tests.
