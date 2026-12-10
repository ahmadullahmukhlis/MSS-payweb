# Transaction session cleanliness guard

Require explicit flushes in selected transaction workflows. Pending ORM changes cause rollback; this does not prevent direct SQL writes or changes already flushed.

Run `pytest tests/test_database_session_cleanliness_contract.py`.
