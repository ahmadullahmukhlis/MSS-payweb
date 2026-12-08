# Transactional database broadcast publishing

Use with the existing BroadcastBus and domain transaction to make broadcast records visible only after commit. Channel authorization remains the responsibility of the application. Polling does not provide exactly-once external delivery.

Run `pytest tests/test_broadcast_transaction_publish.py`.
