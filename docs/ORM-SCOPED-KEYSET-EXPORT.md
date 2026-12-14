# Scoped ORM keyset export iterator

Iterate a trusted filtered ORM query by a single immutable primary key. Existing offset, limit and ordering are intentionally replaced; use simple non-joined queries. Concurrent writes may change results; choose appropriate transaction isolation.

Run `pytest tests/test_orm_scoped_keyset_export.py`.
