# Add deterministic scheduler jitter planning and collision diagnostics

Ten operations:
- `jitter_offset`
- `slot_bounds`
- `slot_plan`
- `ordered_slots`
- `collision_groups`
- `slot_histogram`
- `due_tasks`
- `next_due`
- `recurring_slots`
- `jitter_report`

Run `python -m pytest -q tests/test_jitter_slot_planning_20261217.py`. CI pending.
