# Scoped ORM distinct field count report

Calculate multiple non-null distinct counts from a scoped model query in one SQL statement. Preserve filtering and pagination, but remove ordering. Use trusted field selections and simple model queries; database execution costs still depend on indexes and data volume.

Run `pytest tests/test_orm_scoped_distinct_counts_by_field.py`.
