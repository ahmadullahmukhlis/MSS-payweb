# Verify nested request scope restoration and multiple scoped dependencies

Checks instance identity and restoration in synchronous scopes; it does not simulate concurrent HTTP requests.

Ten regression cases.

Run `pytest tests/test_testing_request_scope_isolation.py tests/test_testing_request_scope_isolation_b65.py`.
