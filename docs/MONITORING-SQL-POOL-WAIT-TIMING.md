# Database connection acquisition timing probe

Use this context manager for explicit SQLAlchemy connection acquisition diagnostics. Timing includes pool checkout and connection establishment; it is not pure pool wait time. It does not commit transactions automatically.

Run `pytest tests/test_monitoring_sql_pool_wait_timing.py`.
