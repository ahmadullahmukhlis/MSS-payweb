# Add API deprecation timeline and response metadata contracts

Ten operations:
- `parse_deprecation`
- `parse_sunset`
- `lifecycle_state`
- `seconds_until_sunset`
- `deprecation_link`
- `migration_headers`
- `apply_deprecation`
- `deprecation_summary`
- `is_deprecated`
- `is_sunset`

Run `python -m pytest -q tests/test_api_deprecation_lifecycle_20261217.py`. CI pending.
