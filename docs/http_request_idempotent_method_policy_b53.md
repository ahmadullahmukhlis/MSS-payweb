# Add explicit application-confirmed idempotent mutation retry policy

Existing API enhancement. Enable application_idempotency only when the endpoint guarantees repeat-safe semantics.

## Regression contracts
1. safe
2. head
3. options
4. default put
5. confirmed put
6. confirmed delete
7. post denied
8. provider
9. not replayable
10. invalid flag

Run `pytest tests/test_http_request_idempotent_method_policy.py tests/test_http_request_idempotent_method_policy_b53.py`.
