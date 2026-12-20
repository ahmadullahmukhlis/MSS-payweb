# Add strict page prop projection and bounded record selection

Ten implementation operations:
- `validate_fields`
- `missing_fields`
- `checked_projection`
- `optional_projection`
- `rename_projection`
- `project_records`
- `projection_report`
- `merge_projections`
- `project_groups`
- `projection_json`

Run `python -m pytest -q tests/test_inertia_projection_contracts_20261217.py`. CI pending.

Projection is shallow and not an authorization boundary. JSON budgets are checked after serialization.
