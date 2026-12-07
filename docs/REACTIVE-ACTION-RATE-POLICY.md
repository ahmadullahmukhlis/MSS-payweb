# Reactive action throttling wrapper

Wrap synchronous reactive action handlers with throttle_action using the existing local or shared RateLimiter and an authenticated principal extractor. Preserve independent authorization and CSRF checks. Limits are per action and principal.

Run `pytest tests/test_reactive_action_rate_policy.py`.
