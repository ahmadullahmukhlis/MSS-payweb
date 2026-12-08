# Scoped test container overrides

Create a separate container for service tests without replacing the live application's bindings. Existing singleton instances are shared by reference; do not use this as an isolation boundary for mutable production services.

Run `pytest tests/test_core_container_context_override.py`.
