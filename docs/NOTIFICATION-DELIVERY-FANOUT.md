# Independent notification channel delivery outcomes

Supply trusted adapters for existing mail, notification or queue services. Failure in one channel does not prevent others; only exception types are reported. Accepted means the adapter returned successfully, not confirmed recipient delivery. Durable retry and idempotency remain the caller's responsibility.

Run `pytest tests/test_notification_delivery_fanout.py`.
