# Canonical HTTP idempotency fingerprints

Use fingerprint to bind an idempotency key to an authenticated principal, method, canonical path and JSON payload. Store the digest alongside the result using an atomic, durable application store. This helper does not implement replay storage or exactly-once execution.

Run `pytest tests/test_http_idempotency_fingerprint.py`.
