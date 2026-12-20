# Add authorized bounded download snapshots and integrity responses

- `validate_download_limits`
- `read_snapshot`
- `snapshot_manifest`
- `verify_snapshot`
- `snapshot_chunks`
- `snapshot_headers`
- `snapshot_response`
- `download_checked`
- `download_verified`
- `download_report`

Test: `python -m pytest -q tests/test_download_snapshot_contracts_20261219.py`. CI pending.

Snapshots are buffered before headers; enforce concurrent memory budgets. Digest is not proof of authenticity.
