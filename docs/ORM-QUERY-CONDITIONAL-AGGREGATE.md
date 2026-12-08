# Scoped conditional aggregate reporting

Count several trusted model predicates over the identities admitted by a scoped query. Duplicate identities are counted once. Conditions must refer only to the selected model; joined or correlated expressions require separate handling.

Run `pytest tests/test_orm_query_conditional_aggregate.py`.
