# Stable frontend API validation error envelope

Opt in to a stable generic validation envelope for frontend clients. Replaces FastAPI's default validation exception handler and intentionally omits specific field paths and submitted input to reduce exposure. Update client error handling and API documentation accordingly.

Run `pytest tests/test_frontend_client_error_envelope.py`.
