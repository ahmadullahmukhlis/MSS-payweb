# ORM deferred column loading guard

Limit ORM column loading and reject implicit loads of omitted fields in a fresh session. Already-loaded identity-map values remain accessible; this is not an authorization boundary.

Run `pytest tests/test_database_query_required_columns.py`.
