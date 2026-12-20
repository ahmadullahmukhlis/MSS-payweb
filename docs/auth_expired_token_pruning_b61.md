# Add user-scoped expired token pruning and explicit preview mode

Dry runs return the bounded number of matching tokens without deleting them. Concurrent changes can affect later cleanup.

Ten regression cases added.

Run `pytest tests/test_auth_expired_token_pruning.py tests/test_auth_expired_token_pruning_b61.py`.
