# Add validated redacted configuration snapshots and comparison workflows

Ten implementation operations:
- `public_snapshot`
- `validate_snapshot`
- `snapshot_bytes`
- `snapshot_digest`
- `read_snapshot`
- `snapshot_changes`
- `write_snapshot`
- `snapshot_matches`
- `require_snapshot`
- `snapshot_report`

Run `python -m pytest -q tests/test_config_snapshot_contracts_20261219.py`. CI pending.

Only explicit public fields are serialized. Values must be safe to disclose; atomic replacement assumes a trusted directory, not protection against concurrent writers.
