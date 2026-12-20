# Add allowlisted route export validation and URL generation

Ten operations:
- `validate_names`
- `checked_routes`
- `route_parameters`
- `route_metadata`
- `route_url`
- `routes_for_method`
- `route_changes`
- `route_json`
- `route_digest`
- `route_report`

Run `python -m pytest -q tests/test_frontend_route_contracts_20261217.py`. CI pending.

Expose only explicitly approved names. URL helper is for single segment parameters, not catch-all paths or authorization.
