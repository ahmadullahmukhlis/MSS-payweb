# Add component registry validation and request rendering workflows

Ten implementation operations:
- `validate_names`
- `component_names`
- `components_under`
- `require_component`
- `missing_components`
- `component_changes`
- `restrict_pages`
- `extend_pages`
- `render_authorized`
- `registry_report`

Run `python -m pytest -q tests/test_inertia_page_registry_workflows_20261219.py`. CI pending.

Registry membership is not authorization; render_authorized requires a request-specific policy.
