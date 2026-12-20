# Add bounded subscription freshness rules and entitlement reports

- `validate_freshness`
- `event_age`
- `event_is_fresh`
- `entitlement_rows`
- `freshness_report`
- `authorized_entitlement_report`
- `strict_entitlement`
- `require_entitlement`
- `remaining_freshness`
- `entitlement_dependency`

Run `python -m pytest -q tests/test_subscription_freshness_diagnostics_20261219.py`. CI pending.

Entitlement checks use local subscription state; freshness is not proof of current provider status. The caller must resolve customer ownership.
