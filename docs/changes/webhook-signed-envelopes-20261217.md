# Add signed webhook envelope and provider replay controls

Ten implemented behaviors:

- Generate timestamp-bound HMAC
- Format versioned signature header
- Reject duplicate signature fields
- Compute signed timestamp age
- Enforce future and past timestamp window
- Verify header against raw body
- Verify signing key rotation
- Scope replay identity by provider
- Claim provider-scoped replay lease
- Verify before claiming replay identity

Run `python -m pytest -q tests/test_webhook_signed_envelopes_20261217.py`.

Caller must derive the event ID from the authenticated raw body. Replay lease is a deduplication mechanism, not a transactional delivery guarantee.
