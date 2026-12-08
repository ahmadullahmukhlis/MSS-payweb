# Composable fail-closed authorization policies

Register a PolicySet as an existing Gate ability. Use trusted identity and resource resolvers. Only explicit True grants access; exceptions propagate and must not be treated as successful authorization. Any-mode grants access if one policy permits.

Run `pytest tests/test_authorization_policy_composition.py`.
