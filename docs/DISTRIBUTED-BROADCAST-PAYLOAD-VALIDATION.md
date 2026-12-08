# Bounded broadcast event payload adapter

Wrap a trusted two-argument broadcast publisher with strict JSON encoding and byte limits. Adapt the callback to the chosen transport. Authorize channel access before publishing; delivery and retry behavior remain the transport's responsibility.

Run `pytest tests/test_distributed_broadcast_payload_validation.py`.
