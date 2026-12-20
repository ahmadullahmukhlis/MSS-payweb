# Add bounded verified object snapshots and text decoding

Ten operations:
- `validate_digest`
- `snapshot`
- `matches_digest`
- `require_digest`
- `verified_text`
- `verified_json`
- `verified_slice`
- `verified_metadata`
- `compare_snapshots`
- `require_snapshot_size`

Run `python -m pytest -q tests/test_verified_snapshot_contracts_20261217.py`. CI pending.

Expected digest must originate from a trusted source. Snapshot comparison checks metadata, not authenticity.
