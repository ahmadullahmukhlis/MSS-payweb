# Authenticated bearer token lifetime endpoint

Mount lifetime_router(auth) to allow clients to inspect the current bearer token expiration without exposing token material. This does not renew or extend tokens.

Run `pytest tests/test_auth_bearer_token_expiry_endpoint.py`.
