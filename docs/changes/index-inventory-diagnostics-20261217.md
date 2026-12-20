# Add database index inventory and coverage diagnostics

Ten operations:
- `index_names`
- `unique_indexes`
- `indexes_for_column`
- `leading_indexes`
- `exact_indexes`
- `unindexed_columns`
- `duplicate_index_groups`
- `index_report`
- `missing_index_names`
- `require_index_prefix`

Run `python -m pytest -q tests/test_index_inventory_diagnostics_20261217.py`. CI pending.
Column-prefix and duplicate-group reports are structural hints, not query-plan guarantees or recommendations to drop indexes.
