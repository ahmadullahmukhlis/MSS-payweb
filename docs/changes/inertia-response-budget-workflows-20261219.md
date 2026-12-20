# Add response budget inspection and configurable bounded rendering

Ten implementation operations:
- `validate_budget`
- `response_bytes`
- `remaining_bytes`
- `fits_budget`
- `budget_report`
- `require_budget`
- `limit_response`
- `budget_policies`
- `component_budget`
- `ComponentBoundedInertia`

Run `python -m pytest -q tests/test_inertia_response_budget_workflows_20261219.py`. CI pending.

Budget is measured on buffered response after render; not a pre-allocation or streaming limit.
