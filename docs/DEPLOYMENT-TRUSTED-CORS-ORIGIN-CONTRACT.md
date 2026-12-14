# Production CORS origin configuration validation

Validate explicit canonical browser origins before configuring CORS middleware. Local HTTP origins require explicit development opt-in. This does not verify domain ownership or replace authentication and CSRF protection.

Run `pytest tests/test_deployment_trusted_cors_origin_contract.py`.
