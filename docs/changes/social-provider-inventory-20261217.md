# Add authorized social provider inventory and linking diagnostics

Ten operations:
- `validate_provider`
- `normalize_providers`
- `authorized_providers`
- `missing_providers`
- `unexpected_providers`
- `is_linked`
- `provider_changes`
- `provider_report`
- `require_provider_policy`
- `authorized_provider_report`

Run `python -m pytest -q tests/test_social_provider_inventory_20261217.py`. CI pending.

Authorization callback must enforce account ownership or appropriate operator access. Only provider names are returned; no subjects or tokens. Linking state is not evidence of a fresh login.
