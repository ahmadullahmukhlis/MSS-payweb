# Bound ORM column selections and allow explicit deferred loading

Existing API enhancement. Regression contracts:

1. selected
2. raises
3. deferred
4. full
5. generator
6. duplicate
7. unknown
8. scalar
9. infinite
10. invalid mode

Run `pytest tests/test_database_query_required_columns.py tests/test_database_query_required_columns_b54.py`.
