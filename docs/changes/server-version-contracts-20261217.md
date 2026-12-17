# Add database version comparison and compatibility policies

Ten operations:
- `numeric_version`
- `compare_versions`
- `version_at_least`
- `version_below`
- `version_in_range`
- `require_dialect`
- `version_string`
- `compatibility_report`
- `database_compatibility`
- `require_compatible_database`

Run `python -m pytest -q tests/test_server_version_contracts_20261217.py`. CI pending.
Only numeric version tuples are supported; nonnumeric vendor suffixes require an explicit adapter.
