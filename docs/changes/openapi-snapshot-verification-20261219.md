# Add bounded OpenAPI snapshot validation, digest verification and method selection

- `select_paths`
- `encode_snapshot`
- `verify_snapshot`
- `checked_snapshot`
- `operation_keys`
- `method_snapshot`
- `snapshot_changes`
- `require_digest`
- `snapshot_report`
- `require_operations`

Test: `python -m pytest -q tests/test_openapi_snapshot_verification_20261219.py`. CI pending.

Trusted schema snapshots only. Digest verifies content, not authenticity; operation changes are conservative path-level comparisons.
