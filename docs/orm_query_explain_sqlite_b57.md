# Bound SQLite query plan results and expose optional detail-only output

This is a SQLite planner diagnostic, not a measurement of execution time.

Ten regression cases cover normal and invalid inputs.

Run `pytest tests/test_orm_query_explain_sqlite.py tests/test_orm_query_explain_sqlite_b57.py`.
