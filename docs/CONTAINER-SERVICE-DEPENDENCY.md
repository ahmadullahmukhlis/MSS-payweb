# FastAPI scoped service resolution dependency

Use Depends(resolve_service(key)) to resolve a trusted registered Container binding from an Application request. ScopeMiddleware must remain enabled for scoped services. Keys must be selected in application code, not taken from user input. Resolution failures propagate.

Run `pytest tests/test_container_service_dependency.py`.
