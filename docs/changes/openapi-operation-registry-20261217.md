# Add operation ID inventory and naming policy checks

Ten operations:
- `operation_inventory`
- `operation_ids`
- `operation_locations`
- `operations_by_tag`
- `operation_method_counts`
- `invalid_operation_names`
- `missing_operation_ids`
- `operation_id_changes`
- `operation_report`
- `require_operation_policy`

Run `python -m pytest -q tests/test_openapi_operation_registry_20261217.py`. CI pending.

Audits cover documented OpenAPI operations, not hidden routes.
