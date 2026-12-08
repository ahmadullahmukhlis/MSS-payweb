# Verified inbound webhook replay guard

For custom webhook protocols using HMAC-SHA256 over timestamp-dot-body, verify the raw request before parsing and use existing shared Leases to claim an authenticated event ID. Retain claims through the replay window. A claim before processing can suppress retry after a crash; use a durable inbox for reliable processing. This is not a replacement for provider-specific Stripe verification.

Run `pytest tests/test_webhook_replay_window.py`.
