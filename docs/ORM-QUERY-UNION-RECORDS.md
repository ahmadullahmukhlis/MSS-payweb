# Scoped ORM union queries

Combine scalar projections from two queries sharing the same model and session. Existing scope predicates remain applied. Limited or offset input queries may require dialect-specific handling; result order is unspecified.

Run `pytest tests/test_orm_query_union_records.py`.
