# Add Inertia protocol Vary normalization and middleware assertions

Ten implementation operations:
- `vary_tokens`
- `required_vary`
- `missing_vary`
- `has_complete_vary`
- `merge_vary`
- `normalize_inertia_vary`
- `vary_report`
- `require_complete_vary`
- `rewrite_response_start`
- `StrictInertiaVary`

Run `python -m pytest -q tests/test_inertia_vary_header_contracts_20261219.py`. CI pending.

Middleware is opt-in; it extends Vary on responses already declaring X-Inertia. It does not substitute for no-store or authorize requests.
