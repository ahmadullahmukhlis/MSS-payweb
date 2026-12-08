# Configurable password enrollment policy

Apply before hashing during registration, password changes and recovery, not to existing login passwords. The optional blocklist must be trusted and must not send raw passwords to external services. Existing auth endpoints are not automatically modified.

Run `pytest tests/test_auth_password_input_policy.py`.
