# Bounded database result streaming

Stream trusted SQLAlchemy statements with bounded row counts and close results on termination. Drivers may buffer results internally. Consumers must close partially consumed generators.

Run `pytest tests/test_database_query_stream_budget.py`.
