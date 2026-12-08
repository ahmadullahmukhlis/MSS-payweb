# Persistent notification delivery receipts

Create the receipt table using an application migration. Register stable delivery IDs before notification dispatch and update status using compare-and-set transitions from trusted provider callbacks. This tracks delivery state; transport dispatch, callback authentication and durable retry remain separate.

Run `pytest tests/test_durable_notification_receipts.py`.
