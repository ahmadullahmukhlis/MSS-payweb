# database-transactions

Opt-in APIs in `pyweb.database_transactions`.

Retries only recognized PostgreSQL serialization/deadlock SQLSTATEs, not arbitrary failures. Callback must be safe to retry; no irreversible external side effects. Retry behavior needs server integration tests.

- `transaction`: `transaction(db) is not None`
- `nested`: `nested(s) is not None`
- `flush`: `flush(s) is None`
- `rollback`: `rollback(s) is None`
- `is_active`: `is_active(s)`
- `in_transaction`: `not in_transaction(s)`
- `connection_dialect`: `connection_dialect(s)=='sqlite'`
- `isolation_level`: `isolation_level(s)=='SERIALIZABLE'`
- `execute_scalar`: `execute_scalar(s,text('SELECT :x'),{'x':2})==2`
- `execute_rows`: `execute_rows(s,text('SELECT 1 AS n'))==[{'n':1}]`
- `serialization_failure`: `serialization_failure(SimpleNamespace(sqlstate='40001'))`
- `retry_transaction`: `retry_transaction(db,lambda session:execute_scalar(session,text('SELECT 2')))==2`

Run `python -m pytest -q tests/test_database_transactions.py`.
