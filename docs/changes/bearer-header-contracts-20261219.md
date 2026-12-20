# Add strict bearer credential parsing and opt-in ASGI validation

- `authorization_values`
- `unique_authorization`
- `parse_bearer`
- `bearer_token`
- `require_bearer`
- `bearer_report`
- `bearer_status`
- `bearer_rejection`
- `StrictBearerHeader`
- `install_bearer_header`

Run `python -m pytest -q tests/test_bearer_header_contracts_20261219.py`. CI pending.

Bearer syntax only, not token validation. Opt-in global middleware can reject public endpoints if required. Never log tokens.
