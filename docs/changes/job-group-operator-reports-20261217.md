# Add authorized job group progress and bounded aggregate reporting

Ten operations:
- `validate_group_counts`
- `count_state`
- `failed_groups`
- `incomplete_groups`
- `completed_fraction`
- `require_visible_group`
- `inspect_groups`
- `aggregate_states`
- `groups_report`
- `require_complete_group`

Run `python -m pytest -q tests/test_job_group_operator_reports_20261217.py`. CI pending.
Every lookup retains the original authorization callback. Aggregate counts describe visible groups, not all requested groups.
