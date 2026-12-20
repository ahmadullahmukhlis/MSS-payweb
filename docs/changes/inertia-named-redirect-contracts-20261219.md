# Add checked named route redirects and local query navigation

Ten implementation operations:
- `validate_route_name`
- `validate_parameters`
- `named_target`
- `query_pairs`
- `target_with_query`
- `named_query_target`
- `redirect_checked`
- `location_named`
- `redirect_allowed`
- `redirect_report`

Run `python -m pytest -q tests/test_inertia_named_redirect_contracts_20261219.py`. CI pending.

Use single-segment parameters and explicitly allowed route names. Named redirects do not authenticate the user or authorize the destination.
