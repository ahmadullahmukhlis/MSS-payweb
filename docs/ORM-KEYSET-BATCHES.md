# Primary-key batch processing

Use batches(Model, session, size=100) for ascending single-primary-key iteration with existing model query predicates and scopes. Keep ordering keys immutable during iteration. Transactions and commits are controlled by the caller; concurrent insertions can appear in subsequent batches.

Run `pytest tests/test_orm_keyset_batches.py`.
