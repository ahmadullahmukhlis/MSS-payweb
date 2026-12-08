# Email verification confirmation API

Mount verification_router(auth). Confirmation consumes existing one-time account actions. The existing local limiter must be supplemented by distributed rate limiting in multi-worker deployments.

Run `pytest tests/test_auth_account_verification_confirmation_api.py`.
