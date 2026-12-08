# Authenticated account security summary

Mount security_summary_router(auth) for a security settings page. Requires account and social tables. The response omits credentials, recovery codes and provider subjects.

Run `pytest tests/test_auth_account_security_summary.py`.
