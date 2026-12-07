# Artisan operations

Run pyweb down --retry 60, pyweb maintenance:status and pyweb up in the application directory. Application reads a persistent marker before new HTTP and WebSocket requests. Existing requests and sockets are not terminated. For multiple hosts use a shared filesystem or coordinated deployment; this is not a distributed maintenance controller.

pyweb completion bash and pyweb completion zsh print static top-level command completion scripts. Regenerate after registering commands.

Set console.providers in config/console.json to a list of trusted module:Class paths. Each class supplies commands(console). The CLI loads these explicitly, in addition to discovered command files.

To isolate a custom Command across workers, set isolation_ttl and implement isolation_database() to return the shared Database. The existing lease table must be migrated. Exit code 75 means contention. The lease is bounded by TTL; it does not renew or fence long-running processes. Set an appropriate TTL and make operations idempotent.

Tests: python -m pytest -q tests/test_console_operations.py tests/test_console.py.

Route caching and domain-specific commands remain separate subsystems. The completion script covers command names, not all arguments.
