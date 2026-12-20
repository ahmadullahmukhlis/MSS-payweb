# Preflight full queue batches and enforce aggregate payload and delay budgets

The aggregate budget measures serialized admission payloads. Database write failures require the caller to roll back the transaction.

Ten regression cases.

Run `pytest tests/test_queue_transactional_dispatch_batch.py tests/test_queue_transactional_dispatch_batch_b62.py`.
