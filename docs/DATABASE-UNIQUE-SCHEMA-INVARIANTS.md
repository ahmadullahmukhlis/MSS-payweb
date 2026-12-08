# Database uniqueness invariant inspection

Check reflected primary keys and unique constraints. Deliberately excludes separately declared unique indexes, whose partial predicates and expressions require additional verification.

Run `pytest tests/test_database_unique_schema_invariants.py`.
