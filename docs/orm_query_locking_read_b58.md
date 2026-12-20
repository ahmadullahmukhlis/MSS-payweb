# Bound PostgreSQL locking reads and add shared lock mode

A SQL row limit is not a unique ORM identity limit. PostgreSQL compilation tests do not establish real lock behavior.

Ten regression cases.

Run `pytest tests/test_orm_query_locking_read.py tests/test_orm_query_locking_read_b58.py`.
