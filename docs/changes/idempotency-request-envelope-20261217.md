# Add canonical idempotency request envelope and key contracts

Ten implemented operations:
- `validate_key`
- `validate_digest`
- `matches_fingerprint`
- `scoped_key`
- `body_digest`
- `binary_fingerprint`
- `query_fingerprint`
- `request_envelope`
- `compare_envelopes`
- `require_single_key`

Run `python -m pytest -q tests/test_idempotency_request_envelope_20261217.py`. CI pending.

These are fingerprint and key primitives, not a durable idempotency store or a guarantee of exactly-once execution.
