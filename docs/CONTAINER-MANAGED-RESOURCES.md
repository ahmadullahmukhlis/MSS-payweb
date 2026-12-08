# Managed dependency resource lifecycle

Use managed_scope with explicit synchronous context-manager factories registered in Container. Resources close in reverse order, including on exceptions. Use transient or scoped factories, not reused singleton context managers. This does not change default HTTP scope middleware.

Run `pytest tests/test_container_managed_resources.py`.
