# Add validated broadcast envelopes and bounded publication batches

Ten operations:
- `validate_name`
- `encode_envelope`
- `prepare_publication`
- `envelope_size`
- `decode_envelope`
- `prepare_batch`
- `publish_batch`
- `publish_authorized`
- `batch_report`
- `envelope_digest`

Run `python -m pytest -q tests/test_broadcast_envelope_contracts_20261217.py`. CI pending.

Batch publishing is not atomic. Digest is a byte-level checksum, not authentication.
