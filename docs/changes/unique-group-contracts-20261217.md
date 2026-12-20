# Add unique constraint coverage and schema comparison

Ten operations:
- `normalize_groups`
- `canonical_groups`
- `missing_groups`
- `extra_groups`
- `single_unique_columns`
- `composite_groups`
- `groups_containing`
- `has_exact_group`
- `unique_group_report`
- `require_exact_groups`

Run `python -m pytest -q tests/test_unique_group_contracts_20261217.py`. CI pending.
Structural groups do not establish null semantics or query-plan behavior.
