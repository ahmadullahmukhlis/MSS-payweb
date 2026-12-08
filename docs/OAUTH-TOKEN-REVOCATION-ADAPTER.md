# OAuth token revocation endpoint adapter

Include the router only if an existing revocation route is not installed. Supply trusted client authentication and a synchronous revocation function that enforces token ownership and silently ignores unknown tokens. The adapter handles form parsing and bounded bodies; it does not itself revoke stored tokens.

Run `pytest tests/test_oauth_token_revocation_adapter.py`.
