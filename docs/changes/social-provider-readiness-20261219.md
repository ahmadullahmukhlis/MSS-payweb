# Add authenticated linked-provider inventory and configuration comparison

- `validate_identity_owner`
- `validate_provider`
- `normalize_providers`
- `linked_providers`
- `provider_comparison`
- `provider_readiness`
- `provider_changes`
- `authorized_providers`
- `authorized_provider_report`
- `provider_readiness_router`

Test: `python -m pytest -q tests/test_social_provider_readiness_20261219.py`. CI pending.

Configured provider list is a trusted application setting; provider readiness is not proof of OAuth connectivity. No external subject or token is returned.
