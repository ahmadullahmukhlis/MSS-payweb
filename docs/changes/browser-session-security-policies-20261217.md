# Add authenticated browser session security policy dependencies

Ten operations:
- `security_flags`
- `read_session_security`
- `validate_policy`
- `missing_security`
- `require_security`
- `security_report`
- `session_security_dependency`
- `verified_session_dependency`
- `mfa_session_dependency`
- `policy_status_router`

Run `python -m pytest -q tests/test_browser_session_security_policies_20261217.py`. CI pending.

Dependencies use existing browser-session authentication and CSRF enforcement. MFA enrollment is not proof of a recent MFA challenge.
