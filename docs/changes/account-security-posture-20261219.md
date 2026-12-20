# Add authenticated account posture checks and bounded security summaries

- `validate_account_id`
- `security_flags`
- `provider_inventory`
- `load_security_summary`
- `validate_requirements`
- `missing_controls`
- `posture_report`
- `require_posture`
- `authorized_posture`
- `posture_router`

Test: `python -m pytest -q tests/test_account_security_posture_20261219.py`. CI pending.

Opt-in router, existing authenticated user dependency. Posture is advisory, not proof of recent MFA. Never return enrollment secrets or external subjects.
