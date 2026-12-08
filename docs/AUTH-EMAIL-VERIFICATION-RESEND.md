# Rate-limited authenticated verification delivery

Mount resend_router with a trusted delivery adapter. Uses stored account email and never returns verification tokens. Delivery failure may leave an unused token. For production configure distributed throttling and durable mail delivery.

Run `pytest tests/test_auth_email_verification_resend.py`.
