# Add required and optional readiness probes with latency policy reports

- `validate_probe_catalog`
- `validate_latency_limit`
- `evaluate_probe`
- `evaluate_catalog`
- `failed_required`
- `degraded_optional`
- `slow_probes`
- `readiness_summary`
- `require_readiness`
- `public_readiness_response`

Test: `python -m pytest -q tests/test_readiness_criticality_policy_20261219.py`. CI pending.

Synchronous probes are timed after completion; a slow or blocking callback is not forcibly interrupted. Configure backend-specific timeouts. Public response excludes probe names.
