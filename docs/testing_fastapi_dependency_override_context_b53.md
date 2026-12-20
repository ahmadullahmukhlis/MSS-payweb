# Add bounded dependency override scopes and optional full restoration

Existing API enhancement. Use only on isolated test applications, not concurrent production traffic.

## Regression contracts
1. request
2. prior
3. nested
4. exception
5. unrelated
6. full restore
7. invalid app
8. invalid mapping
9. invalid callable
10. invalid policy

Run `pytest tests/test_testing_fastapi_dependency_override_context.py tests/test_testing_fastapi_dependency_override_context_b53.py`.
