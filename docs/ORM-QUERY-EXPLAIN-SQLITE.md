# SQLite ORM query plan inspection

Inspect a scoped SQLAlchemy SELECT query plan for SQLite. Use only in authorized development diagnostics. Driver-level execution does not apply custom SQLAlchemy bind processors; complex custom types may be unsupported.

Run `pytest tests/test_orm_query_explain_sqlite.py`.
