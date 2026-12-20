# Add conditional count scope totals and bounded label validation

Totals count distinct model identities within the scope, not repeated joined rows.

Ten regression cases cover normal and invalid inputs.

Run `pytest tests/test_orm_query_conditional_aggregate.py tests/test_orm_query_conditional_aggregate_b57.py`.
