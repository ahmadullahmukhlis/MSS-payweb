# Add bounded lease acquisition policies and multi-key scopes

Ten operations:
- `validate_lease`
- `validate_keys`
- `try_lease`
- `require_lease`
- `multi_lease_scope`
- `run_leased`
- `run_multi_leased`
- `run_if_available`
- `lease_key`
- `lease_plan`

Run `python -m pytest -q tests/test_lease_acquisition_workflows_20261217.py`. CI pending.

All participants must use the same lease backend and keys. No renewal or fencing; expiry can allow overlap.
