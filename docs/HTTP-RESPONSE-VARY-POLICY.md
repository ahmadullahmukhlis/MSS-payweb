# HTTP Vary header merging for response variants

Apply when producing representations negotiated by request headers. Preserves existing Vary entries and wildcard. Does not make personalized responses safe for shared caches; use private or no-store separately.

Run `pytest tests/test_http_response_vary_policy.py`.
