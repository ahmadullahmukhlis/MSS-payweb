# Add scoped FastAPI dependency override contracts and restoration checks

Ten operations:
- `validate_overrides`
- `override_snapshot`
- `override_exists`
- `require_override`
- `override_changes`
- `assert_restored`
- `scoped_overrides`
- `override_value`
- `override_error`
- `without_overrides`

Run `python -m pytest -q tests/test_dependency_override_workflows_20261217.py`. CI pending.

Overrides modify app-global state; do not use concurrently against the same app. Scoped restoration replaces all changes made inside the context.
