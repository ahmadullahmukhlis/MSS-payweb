# Scoped ORM streaming queries

Stream existing Query predicates and scopes without materializing all rows. Keep the transaction open while consuming; collection joined eager loads are incompatible with yield_per. Close early-abandoned generators.

Run `pytest tests/test_orm_query_streaming.py`.
