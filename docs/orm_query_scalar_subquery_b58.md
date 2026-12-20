# Add explicit correlation and optional single-row scalar query limits

Single-row mode limits results rather than verifying uniqueness; supply deterministic ordering.

Ten regression cases.

Run `pytest tests/test_orm_query_scalar_subquery.py tests/test_orm_query_scalar_subquery_b58.py`.
