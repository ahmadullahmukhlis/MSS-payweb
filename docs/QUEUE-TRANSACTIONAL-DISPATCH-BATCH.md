# Atomic independent queue dispatch batch

Enqueue independent jobs using a caller-owned transaction, without group callback semantics. Validate all inputs before dispatch and roll back the transaction if persistence fails.

Run `pytest tests/test_queue_transactional_dispatch_batch.py`.
