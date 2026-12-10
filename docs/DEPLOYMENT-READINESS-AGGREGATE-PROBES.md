# Bounded deployment readiness probe aggregation

Aggregate trusted readiness probes without exposing exception details. Each probe must implement its own I/O timeout; this helper does not enforce a wall-clock deadline. Expose only a minimal aggregate result to public health endpoints.

Run `pytest tests/test_deployment_readiness_aggregate_probes.py`.
