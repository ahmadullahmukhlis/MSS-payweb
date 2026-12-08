# Allowlisted ORM patch assignments

Use with validated request schemas and an application-controlled field allowlist. All field names and nullability are checked before assignment. Authorization, type validation, concurrency and persistence remain caller responsibilities.

Run `pytest tests/test_orm_explicit_column_updates.py`.
