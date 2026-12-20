# Add bounded object snapshot integrity and comparison workflows

- `validate_digest`
- `validate_snapshot_limit`
- `read_snapshot`
- `snapshot_manifest`
- `require_snapshot`
- `read_verified`
- `authorized_snapshot`
- `verified_report`
- `snapshot_difference`
- `verified_batch`

Test: `python -m pytest -q tests/test_verified_object_snapshot_contracts_20261219.py`. CI pending.

Batch reads are individually authorized and bounded, not transactionally consistent across objects. Expected checksums must come from a trusted source.
