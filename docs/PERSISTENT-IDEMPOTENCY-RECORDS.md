# Transactional persistent API idempotency

Create IdempotencyRecord table through an application migration. Execute with the same transaction as database-only domain mutations. A concurrent unique-key collision aborts the transaction; retry in a fresh transaction. Never use for nontransactional external side effects. Application retention and authorization are required.

Run `pytest tests/test_persistent_idempotency_records.py`.
