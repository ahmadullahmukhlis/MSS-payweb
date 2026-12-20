# Add full SQLite integrity diagnostics with opt-in bounded error details

Full integrity checks may be expensive. Details are opt-in because SQLite diagnostics may contain sensitive schema information. This check does not verify foreign-key constraints.

Ten regression cases cover ordinary, failure and boundary behavior.

Run `pytest tests/test_database_sqlite_integrity_check.py tests/test_database_sqlite_integrity_check_b56.py`.
