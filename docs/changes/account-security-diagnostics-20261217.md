# Add authorized account security inspection and policy evaluation

Ten operations:
- `validate_identity`
- `state_flags`
- `provider_names`
- `inspect_security`
- `missing_requirements`
- `require_security`
- `provider_linked`
- `security_changes`
- `policy_report`
- `authorized_policy_report`

Run `python -m pytest -q tests/test_account_security_diagnostics_20261217.py`. CI pending.

Authorization callback must enforce access to the requested account. MFA enrollment is not recent MFA verification; flags are advisory snapshots.
