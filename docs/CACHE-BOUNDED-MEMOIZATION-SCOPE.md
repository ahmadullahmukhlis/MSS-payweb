# Request-local bounded memoization

Resolve a fresh MemoScope per request or job through the application's scoped container. Never share a scope between users or concurrent tasks. It caches None and does not persist beyond its owning scope.

Run `pytest tests/test_cache_bounded_memoization_scope.py`.
