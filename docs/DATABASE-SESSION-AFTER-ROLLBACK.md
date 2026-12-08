# Transaction rollback callback registration

Register a synchronous cleanup callback on a short-lived outer transaction. The callback must not raise, perform work on the ending session, or assume delivery after a process crash. Use for best-effort local cleanup, not financial compensation.

Run `pytest tests/test_database_session_after_rollback.py`.
