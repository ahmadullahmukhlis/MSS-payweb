# Add CORS preflight response contract and deployment regression checks

- `validate_test_origin`
- `validate_preflight_method`
- `validate_test_headers`
- `preflight_headers`
- `cors_observation`
- `check_preflight`
- `require_allowed_preflight`
- `require_denied_preflight`
- `origin_regression_report`
- `require_origin_regression`

Test: `python -m pytest -q tests/test_cors_deployment_response_verification_20261219.py`. CI pending.

Test-only client checks, not an authentication or CSRF mechanism. Credential settings and explicit origins must match the application.
