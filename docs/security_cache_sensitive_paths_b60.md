# Prevent intermediary caching of sensitive response paths

Response headers added by external proxies remain outside the middleware's control.

Ten regression cases added.

Run `pytest tests/test_security_cache_sensitive_paths.py tests/test_security_cache_sensitive_paths_b60.py`.
