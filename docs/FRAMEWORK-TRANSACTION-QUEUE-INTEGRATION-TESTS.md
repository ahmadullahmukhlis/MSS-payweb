# Transactional queue integration test harness

Use queue_test_environment for isolated SQLite dispatch and rollback tests, without production data. The harness only installs the Job table and does not support worker execution requiring additional queue schema. Run separate integration tests for full queue execution, migrations, PostgreSQL and MySQL.

Run `pytest tests/test_framework_transaction_queue_integration_tests.py`.
