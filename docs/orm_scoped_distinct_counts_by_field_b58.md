# Add null-inclusive per-field distinct counts and preserve scoped ordering

Null-inclusive mode adds one distinct category for SQL NULL when present.

Ten regression cases.

Run `pytest tests/test_orm_scoped_distinct_counts_by_field.py tests/test_orm_scoped_distinct_counts_by_field_b58.py`.
