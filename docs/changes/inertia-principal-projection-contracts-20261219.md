# Add authorized identity projection and bounded page context

Ten implementation operations:
- `validate_fields`
- `project_identity`
- `identity_projector`
- `validate_identity`
- `auth_props`
- `combine_props`
- `guest_props`
- `render_guest`
- `render_checked`
- `projection_report`

Run `python -m pytest -q tests/test_inertia_principal_projection_contracts_20261219.py`. CI pending.

Choose an explicit public identity field allowlist; never expose credentials. Authorization must be enforced by caller-provided policy and underlying route.
