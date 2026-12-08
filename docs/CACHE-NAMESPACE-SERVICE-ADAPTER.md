# Namespace-isolated cache service adapter

Register a NamespacedCache in the application container for separately scoped services. The namespace must be selected from authenticated application context. This adapter does not supply access control or bulk namespace invalidation.

Run `pytest tests/test_cache_namespace_service_adapter.py`.
