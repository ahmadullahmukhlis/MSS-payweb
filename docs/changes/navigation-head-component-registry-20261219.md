# Add component-specific head metadata policies and bounded preload inventory

- `validate_component`
- `validate_head`
- `validate_registry`
- `resolve_head`
- `head_callback`
- `head_payload`
- `preload_inventory`
- `head_changes`
- `registry_coverage`
- `registered_navigation`

Test: `python -m pytest -q tests/test_navigation_head_component_registry_20261219.py`. CI pending.

Head callbacks are trusted synchronous code. The existing NavigationHead prop includes title and description, not preload URLs.
