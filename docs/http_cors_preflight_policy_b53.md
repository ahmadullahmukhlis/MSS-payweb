# Bound CORS configuration and validate explicit origins and header tokens

Existing API enhancement. 

## Regression contracts
1. default
2. methods
3. headers
4. credentials
5. invalid method
6. invalid header
7. wildcard origin
8. invalid port
9. empty query
10. bounded

Run `pytest tests/test_http_cors_preflight_policy.py tests/test_http_cors_preflight_policy_b53.py`.
