# Add vector integrity diagnostics and bounded audit reports

Ten operations:
- `validate_audit`
- `valid_count`
- `invalid_count`
- `invalid_ratio`
- `audit_clean`
- `require_clean_audit`
- `audit_summary`
- `audit_index_report`
- `audit_changes`
- `require_invalid_budget`

Run `python -m pytest -q tests/test_vector_audit_contracts_20261217.py`. CI pending.
Changes are differences between sampled invalid keys, not proof of repair or deletion.
