# Add HTTP route method contracts and composable dependencies

Ten operations:
- `normalize_methods`
- `allow_value`
- `method_allowed`
- `with_head`
- `intersect_methods`
- `method_report`
- `require_safe_methods`
- `require_with_head`
- `require_intersection`
- `method_policy`

Run `python -m pytest -q tests/test_route_method_contracts_20261217.py`. CI pending.

Opt-in method dependencies do not register routes or replace authorization.
