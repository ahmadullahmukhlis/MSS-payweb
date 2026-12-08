# Database connection readiness diagnostic

Use a protected readiness endpoint to check database connectivity without exposing connection credentials or raw exception details. Configure driver-level connect and query timeouts separately. This is not a schema readiness or replica consistency check.

Run `pytest tests/test_database_connection_health.py`.
