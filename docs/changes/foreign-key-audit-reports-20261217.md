# Add SQLite foreign key audit triage and integrity reports

Ten operations:
- `validate_audit_report`
- `violation_count`
- `affected_tables`
- `parent_tables`
- `violations_for_table`
- `constraint_counts`
- `audit_is_clean`
- `require_clean_foreign_keys`
- `audit_summary`
- `foreign_key_report`

Run `python -m pytest -q tests/test_foreign_key_audit_reports_20261217.py`. CI pending.
Counts cover the returned sample; a truncated audit cannot certify integrity.
