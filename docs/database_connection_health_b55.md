# Make database health timing failure-isolated and add optional latency readiness budgets

Existing database API enhancement with ten regression cases. Latency budgets classify completed probes; they do not interrupt database connection attempts. Invalid timing reports null.

Run `pytest tests/test_database_connection_health.py tests/test_database_connection_health_b55.py`.
