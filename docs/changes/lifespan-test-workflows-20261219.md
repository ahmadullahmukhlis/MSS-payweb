# Add application lifespan assertions and lifecycle test workflows

- `validate_application`
- `validate_cycles`
- `lifespan_state`
- `require_state_keys`
- `capture_lifespan`
- `run_in_lifespan`
- `repeat_lifespan`
- `lifespan_http`
- `assert_cleanup_on_error`
- `lifespan_cycle_report`

Test: `python -m pytest -q tests/test_lifespan_test_workflows_20261219.py`. CI pending.

Use dedicated test apps. Lifespan context checks lifecycle callbacks but does not emulate ASGI server state propagation.
