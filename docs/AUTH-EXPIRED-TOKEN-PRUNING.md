# Bounded expired access token cleanup

Register a periodic trusted scheduler task that calls prune_tokens. Each transaction removes a bounded set of expired access tokens and does not remove valid tokens. Browser sessions, OAuth grants and audit data need their own retention policies.

Run `pytest tests/test_auth_expired_token_pruning.py`.
