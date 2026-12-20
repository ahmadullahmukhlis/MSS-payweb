# Add root-bound cancellable cache invalidation plans and bounded key validation

Call cancellation after the unit of work if reusing the session. It must run outside SQLAlchemy event dispatch. Cache errors after a database commit cannot undo committed data.

Ten regression cases.

Run `pytest tests/test_cache_transactional_invalidation_plan.py tests/test_cache_transactional_invalidation_plan_b63.py`.
