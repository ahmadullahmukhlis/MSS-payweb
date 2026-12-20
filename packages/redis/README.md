# MSS PyWeb redis

Redis cache and broadcasting adapters with connection checks. Illuminate-inspired companion using the matching core.

redis_health performs a single PING on an application-provided client without exposing connection strings or error details. Configure socket timeouts and TLS in your client. Exposes RedisCache and ephemeral RedisBroadcast; no live Redis connection is required by the unit tests.

Build with `python -m build packages/redis` and install alongside the matching core wheel. Not yet published to PyPI. Full Laravel parity is not claimed.
