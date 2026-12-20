# Bound HTTPS origin policies and reject ambiguous URL authorities

Existing API enhancement. Origin allowlists do not replace DNS/IP egress controls.

## Regression contracts
1. allowed
2. default port
3. different port
4. zero port
5. empty port
6. encoded authority
7. empty fragment
8. base query
9. bounded
10. redirect policy

Run `pytest tests/test_http_client_origin_policy.py tests/test_http_client_origin_policy_b53.py`.
