# Conditional JSON responses using weak ETags

Use only for GET and HEAD routes after authentication and authorization. The weak validator is derived from deterministic JSON bytes. The response permits private storage with revalidation; do not use for sensitive no-store content. The supported comparison handles generated tags and wildcard, not arbitrary quoted commas.

Run `pytest tests/test_http_conditional_response_cache.py`.
