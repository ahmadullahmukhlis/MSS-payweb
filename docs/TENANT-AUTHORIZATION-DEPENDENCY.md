# Tenant membership authorization dependency

Use require_tenant as a FastAPI dependency on tenant-specific routes. Supply an authenticated user dependency and a trusted membership callback. Use the returned tenant ID in every query and mutation. This is not database row-level security.

Run `pytest tests/test_tenant_authorization_dependency.py`.
