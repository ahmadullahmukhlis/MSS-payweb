# Password confirmation for sensitive bearer routes

Use on rate-limited sensitive POST routes. This confirms a password for the current bearer principal; it does not replace MFA or provide a reusable step-up session.

Run `pytest tests/test_auth_password_confirmation_dependency.py`.
