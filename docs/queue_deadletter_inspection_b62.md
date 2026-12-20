# Bound dead-letter replay and add filtered error-safe inspection

Replay validates the raw inventory before deduplication. Restrict this operator API to authorized users; error text can be sensitive.

Ten regression cases.

Run `pytest tests/test_queue_deadletter_inspection.py tests/test_queue_deadletter_inspection_b62.py`.
