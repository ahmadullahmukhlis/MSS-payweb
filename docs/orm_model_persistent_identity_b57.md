# Support explicit detached identity comparisons and optional same-session checks

Existing ORM API enhancement with ten regression cases. Identity keys alone do not prove that two sessions target the same physical database.

Run `pytest tests/test_orm_model_persistent_identity.py tests/test_orm_model_persistent_identity_b57.py`.
