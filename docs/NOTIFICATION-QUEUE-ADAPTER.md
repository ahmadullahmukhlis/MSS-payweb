# Queue-backed notification retry adapter

Register trusted notification channel adapters with the existing Queue. Stable delivery IDs enable provider-side deduplication. Queue retries exceptions; channel adapters must raise on retryable failures and avoid duplicate external delivery. Sensitive payloads require protection and retention policies.

Run `pytest tests/test_notification_queue_adapter.py`.
