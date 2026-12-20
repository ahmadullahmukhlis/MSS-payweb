# orm-query-distinct-values

Build bounded distinct projections using trusted SQLAlchemy columns. Ordering is cleared; limited results are not guaranteed deterministic. The supplied query should be a plain SELECT without preexisting distinct-on semantics.

Import from `pyweb.orm_query_distinct_values`. Run `python -m pytest tests/test_orm_query_distinct_values_1568.py`.
