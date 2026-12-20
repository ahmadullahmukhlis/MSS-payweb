# Add named scheduler dependency checks and readiness decisions

Ten operations:
- `validate_checks`
- `check_outcomes`
- `ready_dependencies`
- `blocked_dependencies`
- `readiness_report`
- `require_ready`
- `guarded_named_task`
- `any_ready`
- `guarded_alternative_task`
- `combine_checks`

Run `python -m pytest -q tests/test_scheduler_readiness_policy_20261217.py`. CI pending.
