# Add database view inventory and definition comparison

Ten operations:
- `view_names`
- `validate_view_selection`
- `missing_views`
- `extra_views`
- `view_definition`
- `definition_inventory`
- `definition_mismatches`
- `view_changes`
- `view_report`
- `require_view_definitions`

Run `python -m pytest -q tests/test_database_view_diagnostics_20261217.py`. CI pending.
Definitions are compared literally, not semantically. Restrict diagnostic access to administrators.
