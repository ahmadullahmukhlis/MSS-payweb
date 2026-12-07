# Explicit OAuth scope approval policy

Use ScopePolicy in the authorization server's client registration and consent handlers to restrict requested scopes, apply explicit defaults and prevent escalation. This is an opt-in policy component; it does not replace OAuth protocol validation or automatically change token issuance.

Run `pytest tests/test_oauth_scope_policy.py`.
