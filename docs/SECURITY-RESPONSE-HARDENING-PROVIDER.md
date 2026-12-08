# Opt-in application response security provider

Register ResponseSecurityProvider on Application to add conservative browser response headers while preserving explicit application overrides. Enable HSTS only on a verified HTTPS deployment. CSP, CSRF, authentication, error handling outside middleware and proxy security require separate configuration.

Run `pytest tests/test_security_response_hardening_provider.py`.
