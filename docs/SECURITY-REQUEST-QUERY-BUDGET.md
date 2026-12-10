# ASGI query string resource budget

Reject excessive raw query string bytes and ampersand-delimited fields before application parsing. Configure proxy URI limits independently. This is a resource bound, not query parameter validation.

Run `pytest tests/test_security_request_query_budget.py`.
