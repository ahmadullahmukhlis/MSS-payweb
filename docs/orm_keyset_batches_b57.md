# Support bounded ascending and descending keyset iteration

Existing ORM API enhancement with ten regression cases. Use a stable primary key; concurrent modifications may affect the inventory.

Run `pytest tests/test_orm_keyset_batches.py tests/test_orm_keyset_batches_b57.py`.
