# Rollback-isolated database integration testing

Use isolated_session for integration tests with a connection-scoped outer transaction. Avoid calling session.commit on SQLite without configuring explicit transaction control; SQLite driver savepoint behavior can otherwise escape the outer rollback. Operations opening unrelated connections are not isolated. assert_no_changes checks row counts only, not row contents. Use dedicated disposable test databases.

Run `pytest tests/test_testing_transaction_boundaries.py`.
