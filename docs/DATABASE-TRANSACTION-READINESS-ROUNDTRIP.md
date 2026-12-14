# Database transaction round-trip readiness check

Check an actual framework transaction and simple scalar query without exposing database errors. Configure connection timeouts independently; this does not verify migrations or write privileges.

Run `pytest tests/test_database_transaction_readiness_roundtrip.py`.
