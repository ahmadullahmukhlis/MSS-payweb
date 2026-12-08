# One-time password reset confirmation route

Mount reset_router(auth) to expose the existing one-time recovery transaction. Password reset revokes bearer tokens and browser sessions. Recovery delivery is separate; add distributed limits and ensure request bodies are never logged.

Run `pytest tests/test_auth_password_reset_confirmation_route.py`.
