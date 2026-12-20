# Add application lifespan scenario and state assertions

Ten operations:
- `state_mapping`
- `require_state_keys`
- `assert_state_values`
- `capture_state`
- `run_in_lifespan`
- `lifespan_scenarios`
- `assert_startup_state`
- `lifespan_client`
- `request_in_lifespan`
- `lifespan_report`

Run `python -m pytest -q tests/test_lifespan_test_workflows_20261217.py`. CI pending.

State snapshots are shallow. Use a fresh test app where startup is not repeatable.
