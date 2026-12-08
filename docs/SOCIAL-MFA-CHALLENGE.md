# One-time social MFA completion service

Install challenge table through a reviewed migration. Issue only after verified OAuth identity and browser-bound state; complete under rate limiting in the same transaction as session creation. Never issue an authenticated session before successful MFA. Existing SocialLogin callback is not automatically wired to this service.

Run `pytest tests/test_social_mfa_challenge.py`.
