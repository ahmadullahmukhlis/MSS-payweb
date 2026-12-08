# Explicit password hash upgrade workflow

Use with rate-limited, already authorized credential maintenance workflows. The conditional update avoids overwriting a concurrently changed password. This is not an authentication endpoint and does not verify MFA; existing login already performs its own rehash.

Run `pytest tests/test_auth_password_rehash_workflow.py`.
