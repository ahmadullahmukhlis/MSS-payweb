# Explicit tenant-scoped ORM access

Use TenantAccess with a tenant ID obtained from trusted authentication. It scopes read queries and forces tenant ownership on create. It is not database row-level security and does not prevent bypass through raw sessions, relationships or direct model access.

Run `pytest tests/test_tenant_query_boundary.py`.
