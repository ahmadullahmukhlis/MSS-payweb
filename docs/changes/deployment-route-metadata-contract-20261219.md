# Add route name, method, schema visibility and duplicate registration checks

- `validate_route_spec`
- `validate_route_specs`
- `route_metadata`
- `duplicate_registrations`
- `route_contract_report`
- `require_route_metadata`
- `schema_routes`
- `route_metadata_changes`
- `require_absent_routes`
- `MetadataRouteGuard`

Test: `python -m pytest -q tests/test_deployment_route_metadata_contract_20261219.py`. CI pending.

Checks top-level FastAPI APIRoute registrations only; mount contents and route-pattern overlap require separate review. Run after registration.
