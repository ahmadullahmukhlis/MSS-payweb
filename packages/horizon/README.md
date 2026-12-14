# MSS PyWeb horizon
Queue supervision, telemetry and operator controls. Run python -m build packages/horizon, then install the companion and matching core wheel. The companion exposes existing implementations, not independent duplicated code. Configure application authorization, infrastructure, and migrations explicitly. This package is not yet published to PyPI.

## Integrated runtime APIs

The matching companion now exports `worker_history`, `job_backlog`, `expired_leases` directly. These are the same core implementations; existing trusted scopes, provider verification, and authorization requirements still apply. Consult the corresponding core service documentation before deployment.
