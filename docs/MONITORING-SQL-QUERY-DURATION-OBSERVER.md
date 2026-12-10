# SQL execution duration observation

Attach to a SQLAlchemy engine before serving requests. Observes cursor execution success and failure without retaining SQL or parameters. Does not include result iteration time. Remove listeners only when concurrent engine operations have stopped.

Run `pytest tests/test_monitoring_sql_query_duration_observer.py`.
