# Normalize isolation level allowlists with bounded input validation

Normalization is opt-in; the original reported isolation level is returned.

Ten regression cases cover ordinary, failure and boundary behavior.

Run `pytest tests/test_database_transaction_isolation_probe.py tests/test_database_transaction_isolation_probe_b56.py`.
