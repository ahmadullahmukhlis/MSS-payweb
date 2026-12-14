# Temporary FastAPI test dependency overrides

Use with disposable FastAPI applications to restore test dependencies even on failure. Overrides are application-global; avoid concurrent tests sharing the same app instance.

Run `pytest tests/test_testing_fastapi_dependency_override_context.py`.
