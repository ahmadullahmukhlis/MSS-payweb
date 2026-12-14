# Ambiguous Authorization header rejection

Use for bearer-token APIs that do not support comma-containing authentication schemes such as Digest. Reject ambiguous credentials before authentication. This middleware does not validate token authenticity.

Run `pytest tests/test_security_duplicate_authorization_header.py`.
