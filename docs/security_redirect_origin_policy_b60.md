# Reject ambiguous redirect origins and bound trusted origin inventories

This policy checks redirect destinations, not the security of the destination application.

Ten regression cases added.

Run `pytest tests/test_security_redirect_origin_policy.py tests/test_security_redirect_origin_policy_b60.py`.
