# Bind post-commit invalidation to its original transaction and bound key admission

Listeners become inert after the original transaction. Call the returned detach function outside event dispatch to release references on reused sessions. Backend failures after commit cannot roll back committed data.

Ten regression cases.

Run `pytest tests/test_cache_transactional_invalidation.py tests/test_cache_transactional_invalidation_b63.py`.
