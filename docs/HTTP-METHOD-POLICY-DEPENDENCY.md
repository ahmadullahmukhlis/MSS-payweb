# Explicit endpoint method admission policy

Apply to shared multi-method handlers where a server-defined policy permits fewer methods than the route. Prefer explicit route registration when possible. Does not replace method-specific authorization or CSRF validation.

Run `pytest tests/test_http_method_policy_dependency.py`.
