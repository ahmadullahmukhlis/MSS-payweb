# Fail-closed authorization policy composition

Combine trusted synchronous authorization callbacks before registration with the framework Gate. Only literal True grants access; exceptions propagate and never grant access. Do not use truthy nonboolean values as policy results.

Run `pytest tests/test_security_authorization_policy_composition.py`.
