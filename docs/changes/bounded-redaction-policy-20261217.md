# Add bounded structured redaction policies and safe diagnostics

Ten operations:
- `normalize_field_names`
- `sensitive_field`
- `bounded_redact`
- `redact_json`
- `redact_records`
- `redact_headers`
- `redact_query`
- `redaction_counts`
- `redact_selected`
- `require_redaction_budget`

Run `python -m pytest -q tests/test_bounded_redaction_policy_20261217.py`. CI pending.
Redaction is based on explicitly selected keys, not free-text secret detection. Marker counts include identical literal marker strings. Do not log arbitrary sensitive data.
