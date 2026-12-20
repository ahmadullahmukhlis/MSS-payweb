# Add explicit scheduler lease scopes and overlap diagnostics

Ten operations:
- `lock_name`
- `lock_report`
- `with_ttl`
- `with_callback`
- `with_name`
- `run_with_outcome`
- `run_required`
- `run_observed`
- `lease_scope`
- `run_in_scope`

Run `python -m pytest -q tests/test_scheduler_lease_contracts_20261217.py`. CI pending.
Lease expiry may allow overlap if a callback runs longer than its TTL. No lease renewal is implemented.
