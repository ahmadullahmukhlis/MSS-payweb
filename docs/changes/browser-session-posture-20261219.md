# Add authenticated browser-session security posture and configuration diagnostics

- `validate_uid`
- `session_security_flags`
- `load_session_security`
- `session_configuration`
- `validate_session_policy`
- `session_policy_gaps`
- `session_posture`
- `require_session_posture`
- `session_posture_dependency`
- `session_posture_router`

Test: `python -m pytest -q tests/test_browser_session_posture_20261219.py`. CI pending.

Configured secure flag and TTL are not a measurement of current session lifetime. MFA enrollment is not proof of recent MFA authentication. Use the existing authenticated session dependency; do not substitute posture for authentication.
