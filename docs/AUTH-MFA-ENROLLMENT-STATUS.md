# Authenticated MFA enrollment status route

Mount status_router(auth) on the application to support MFA enrollment settings screens. Uses the existing authenticated account and never exposes MFA secrets.

Run `pytest tests/test_auth_mfa_enrollment_status.py`.
