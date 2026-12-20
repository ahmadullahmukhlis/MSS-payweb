# Validate response header stripping rules and bound configuration

Only configure headers that are safe to remove. ASGI server or reverse proxy headers appended after the application are outside this middleware's control.

Ten regression cases added.

Run `pytest tests/test_security_protected_response_header_stripping.py tests/test_security_protected_response_header_stripping_b59.py`.
