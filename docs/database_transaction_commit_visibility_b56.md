# Add custom visibility comparators and validate callback contracts before writes

Writes are committed before checking visibility; use a disposable database. Custom comparators must return a boolean.

Ten regression cases cover ordinary, failure and boundary behavior.

Run `pytest tests/test_database_transaction_commit_visibility.py tests/test_database_transaction_commit_visibility_b56.py`.
