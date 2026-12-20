# Add explicit route method inventories and security review gates

- `method_inventory`
- `validate_approved`
- `write_routes`
- `missing_approved`
- `exact_method_diff`
- `duplicate_methods`
- `method_changes`
- `method_report`
- `require_write_policy`
- `require_exact_methods`

Run `python -m pytest -q tests/test_route_method_policy_contracts_20261219.py`. CI pending.

Audits top-level FastAPI routes only, not mounted subapps or actual authorization enforcement.
