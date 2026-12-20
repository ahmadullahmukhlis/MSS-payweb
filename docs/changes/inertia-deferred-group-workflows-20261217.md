# Add deferred prop group validation and composition

Ten implementation operations:
- `validate_groups`
- `compose_groups`
- `group_names`
- `group_inventory`
- `prop_groups`
- `select_groups`
- `select_props`
- `group_changes`
- `group_report`
- `require_group_props`

Run `python -m pytest -q tests/test_inertia_deferred_group_workflows_20261217.py`. CI pending.

Composition does not execute loaders; caller must authorize each prop.
