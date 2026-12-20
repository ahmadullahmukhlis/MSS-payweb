# Add single-use transactional invalidation registration and failure reporting

- `validate_invalidation_keys`
- `invalidation_request`
- `invalidate_keys`
- `retry_invalidation`
- `invalidation_summary`
- `require_invalidation_success`
- `register_one_shot`
- `detach_registration`
- `registration_report`
- `require_committed_invalidation`

Test: `python -m pytest -q tests/test_cache_invalidation_outcomes_20261219.py`. CI pending.

Opt-in registration; detach outside SQLAlchemy event dispatch after the root transaction ends. Failures are reported after commit and cannot roll back committed data. No durable delivery guarantee.
