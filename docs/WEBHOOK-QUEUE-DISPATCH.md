# Authenticated webhook event queue dispatch

Call enqueue_verified only after authenticating provider signatures. Register source-specific handlers that perform transactional deduplication using stable event IDs. Queue dispatch may share a domain transaction. This adapter does not verify signatures or deduplicate by itself.

Run `pytest tests/test_webhook_queue_dispatch.py`.
