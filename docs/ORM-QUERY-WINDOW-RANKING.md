# Scoped ORM window ranking

Generate SQL window ranks over scoped ORM queries. Ties share ranks and have unspecified order. Requires a database supporting window functions; apply trusted field and authorization policies.

Run `pytest tests/test_orm_query_window_ranking.py`.
