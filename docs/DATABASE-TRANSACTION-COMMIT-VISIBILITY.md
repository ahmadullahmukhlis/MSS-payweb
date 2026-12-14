# Independent session commit visibility contract

Run against a disposable database to verify committed changes are visible in a new ORM session. The test writes real data and does not guarantee separate physical connections or distributed replica consistency.

Run `pytest tests/test_database_transaction_commit_visibility.py`.
