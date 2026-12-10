# Scoped SQL statement count diagnostics

Install once on a SQLAlchemy engine and scope counts around synchronous work. Nested scopes count independently. No SQL or parameters are recorded. Explicitly close the counter during teardown; cross-thread propagation depends on execution context.

Run `pytest tests/test_monitoring_sql_statement_count_scope.py`.
