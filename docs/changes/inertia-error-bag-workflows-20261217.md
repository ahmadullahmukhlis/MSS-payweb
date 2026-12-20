# Add bounded named error bag composition and field diagnostics

Ten implementation operations:
- `validate_bags`
- `merge_bags`
- `select_bag`
- `select_fields`
- `field_names`
- `error_count`
- `nonempty_bags`
- `without_fields`
- `bag_report`
- `bag_json`

Run `python -m pytest -q tests/test_inertia_error_bag_workflows_20261217.py`. CI pending.

Messages must be safe for clients. Do not include secrets or submitted sensitive values.
