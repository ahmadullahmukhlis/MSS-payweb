# Restore overridden container factory and scoped state after test mutations

Existing API enhancement. Use only in synchronous tests; do not share a container with concurrent request workers while overriding bindings.

## Regression contracts
1. instance
2. new
3. factory
4. singleton
5. scope
6. nested
7. exception
8. unrelated
9. bound
10. mapping

Run `pytest tests/test_testing_container_binding_overrides.py tests/test_testing_container_binding_overrides_b53.py`.
