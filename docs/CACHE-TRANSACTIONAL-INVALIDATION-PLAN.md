# Transactional cache invalidation plan

Attach invalidation to a short-lived Database transaction session. For reused sessions call the returned cleanup function outside event dispatch. Cache errors after commit cannot roll back database changes; use an outbox for durable invalidation.

Run `pytest tests/test_cache_transactional_invalidation_plan.py`.
