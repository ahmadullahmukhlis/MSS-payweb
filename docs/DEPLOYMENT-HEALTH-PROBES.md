# Opt-in deployment readiness probes

Include health_router(db, checks) in Application. Liveness is process-only; readiness checks the database plus trusted synchronous callbacks and returns 503 when unavailable. Configure strict timeouts in adapters and restrict readiness endpoints to infrastructure if check names are sensitive.

Run `pytest tests/test_deployment_health_probes.py`.
