# Validate scope inventories and deny malformed granted scopes

Malformed granted scope inventories fail closed. Loader database failures propagate rather than granting access.

Ten regression cases added.

Run `pytest tests/test_security_authorization_scope_boundary.py tests/test_security_authorization_scope_boundary_b61.py`.
