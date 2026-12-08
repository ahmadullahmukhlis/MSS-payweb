# Explicit API CORS policy provider

Register CorsPolicyProvider with Application and leave Settings.cors_origins empty. Explicit origins, methods, headers, credentials and preflight lifetime are configurable. CORS is a browser policy, not authentication or CSRF protection.

Run `pytest tests/test_http_cors_preflight_policy.py`.
