# Authentication guards

Existing Auth endpoints remain unchanged. Use auth.guards.require("api") for bearer tokens, auth.guards.require("web") for browser sessions, or auth.guards.require("api","web") for ordered credential selection. Optional and guest dependencies are available. Invalid credentials raise an HTTP error rather than falling through. Browser sessions retain existing CSRF checks.

Register trusted custom guards using AuthManager.register and CallbackGuard. A guard returns Principal or None for absent credentials; invalid credentials must raise an appropriate HTTPException. Custom user providers implement retrieve(session, identity). Return only explicitly public attributes; the framework does not sanitize custom provider attributes. Do not use user-controlled headers as identity without verified credentials. Built-in tokens and sessions remain bound to the existing users table; replacing password login, registration, or credential issuance is outside this adapter.

Run python -m pytest -q tests/test_auth_guards.py. Real production security review remains required.
