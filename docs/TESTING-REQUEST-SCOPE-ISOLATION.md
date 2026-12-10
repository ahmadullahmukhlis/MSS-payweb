# Request-scoped dependency isolation regression harness

Run against a disposable container to verify a scoped factory returns a stable object within a scope but a new object across scopes. This does not exercise concurrent ASGI requests.

Run `pytest tests/test_testing_request_scope_isolation.py`.
