# Dead-letter queue inspection and bounded replay

Use DeadLetters with Queue to list failed jobs without disclosing payloads and replay selected IDs through the existing retry method. Restrict access to trusted operators. Replay is not atomic across IDs and handlers must be idempotent.

Run `pytest tests/test_queue_deadletter_inspection.py`.
