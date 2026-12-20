# Add worker lease health contracts and multi-queue reporting

Ten operations:
- `validate_health`
- `unhealthy_leases`
- `lease_budget_remaining`
- `lease_budget_exceeded`
- `require_healthy_leases`
- `lease_report`
- `lease_changes`
- `unhealthy_queues`
- `probe_queues`
- `fleet_health_report`

Run `python -m pytest -q tests/test_worker_lease_diagnostics_20261217.py`. CI pending.
Reports are snapshots of running-job leases, not proof that workers are alive.
