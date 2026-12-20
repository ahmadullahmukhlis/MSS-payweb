# Expose transaction retry reasons and opt-in lock contention handling

Classification only; callers must retry the complete transaction with bounded attempts and backoff.

Ten regression cases cover ordinary, failure and boundary behavior.

Run `pytest tests/test_database_transaction_retry_classification.py tests/test_database_transaction_retry_classification_b56.py`.
