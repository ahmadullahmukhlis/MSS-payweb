# Preserve ORM projection limits and bound column inventories

Existing API enhancement. Regression contracts:

1. projection
2. filter
3. one limit
4. zero limit
5. row budget
6. exact
7. column order
8. unknown
9. duplicate
10. infinite

Run `pytest tests/test_database_query_projection_budget.py tests/test_database_query_projection_budget_b54.py`.
