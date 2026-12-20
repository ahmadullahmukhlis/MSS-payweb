# Add typed environment contract validation and redacted readiness diagnostics

- `validate_name`
- `validate_schema`
- `parse_value`
- `environment_report`
- `require_environment`
- `load_environment`
- `required_names`
- `merge_schemas`
- `schema_changes`
- `require_port`

Test: `python -m pytest -q tests/test_environment_contract_schema_20261219.py`. CI pending.

Reports omit values; loaded values may contain secrets and must not be logged. Only explicit canonical boolean and integer formats accepted.
