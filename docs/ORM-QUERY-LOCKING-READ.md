# Transactional ORM row locking

Acquire PostgreSQL row locks on a scoped ORM query inside a caller-owned transaction. Keep the selected set bounded and transaction short. External PostgreSQL concurrency tests are required.

Run `pytest tests/test_orm_query_locking_read.py`.
