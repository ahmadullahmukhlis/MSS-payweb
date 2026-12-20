# Check transaction readiness only after successful context exit

Attempts are bounded and synchronous. No network timeout is imposed; configure the database driver separately.

Ten regression cases cover ordinary, failure and boundary behavior.

Run `pytest tests/test_database_transaction_readiness_roundtrip.py tests/test_database_transaction_readiness_roundtrip_b56.py`.
