# Add composable request-scoped shared prop policies

Ten implementation operations:
- `validate_providers`
- `compose_providers`
- `extend_pipeline`
- `conditional_provider`
- `selected_provider`
- `require_props`
- `bounded_pipeline`
- `pipeline_report`
- `namespace_provider`
- `require_allowed_props`

Run `python -m pytest -q tests/test_inertia_shared_prop_workflows_20261217.py`. CI pending.

Providers run synchronously and per request; callbacks must enforce authorization and avoid exposing secrets. Prop budgets are checked after evaluation.
