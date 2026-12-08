# ORM explicit field change tracking

Inspect pre-flush SQLAlchemy attribute history using explicitly allowed fields. Unknown previous values are marked, not inferred. This is not a durable audit trail, and in-place mutations of untracked mutable objects may not appear.

Run `pytest tests/test_orm_model_update_field_snapshot.py`.
