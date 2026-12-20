# Validate password rehash admission and handle malformed stored hashes safely

The compare-and-swap update prevents overwriting a concurrently changed password hash. Caller transaction management and login throttling remain necessary.

Ten regression cases added.

Run `pytest tests/test_auth_password_rehash_workflow.py tests/test_auth_password_rehash_workflow_b61.py`.
