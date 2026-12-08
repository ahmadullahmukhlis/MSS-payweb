# Verified account route dependency

Install the dependency on routes requiring verified email. It checks the stored account state on each request and does not replace authentication.

Run `pytest tests/test_auth_verified_email_dependency.py`.
