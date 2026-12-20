# Add method override query and header rejection policies

- `override_headers`
- `validate_query_keys`
- `override_query_keys`
- `override_report`
- `override_status`
- `require_no_override`
- `override_rejection`
- `method_override_dependency`
- `StrictRejectMethodOverride`
- `install_override_guard`

Run `python -m pytest -q tests/test_method_override_admission_contracts_20261219.py`. CI pending.

Rejects specified headers and query parameters only. Disable form-based and proxy override mechanisms separately.
