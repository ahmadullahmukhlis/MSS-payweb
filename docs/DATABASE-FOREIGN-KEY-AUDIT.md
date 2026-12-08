# SQLite foreign key integrity audit

Run from an authorized maintenance process. Reports bounded samples of SQLite foreign key violations without repairing data. Database scanning may still be expensive; do not expose the results publicly.

Run `pytest tests/test_database_foreign_key_audit.py`.
