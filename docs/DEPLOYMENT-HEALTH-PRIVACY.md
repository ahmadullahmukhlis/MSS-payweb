# Public deployment health probes

Set health_router(db, checks, expose_checks=False) for a public readiness endpoint that returns only aggregate status. All checks still run and determine HTTP 200 versus 503. Detailed dependency names remain available by default for existing internal deployments; expose them only on a trusted network. Both liveness and readiness responses are non-cacheable.

Probe names are bounded ASCII identifiers. Checks must be synchronous and return literal True to indicate readiness; exceptions and accidentally returned awaitables are treated as unavailable without exposing internal errors. Keep each probe's own network and database timeouts bounded. Liveness does not query dependencies.
