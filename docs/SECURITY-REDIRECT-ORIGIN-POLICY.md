# Allowlisted external redirect policy

Validate externally directed browser redirects against explicit HTTPS origins. This does not authorize server-side fetching or prevent an allowed destination from redirecting elsewhere.

Run `pytest tests/test_security_redirect_origin_policy.py`.
