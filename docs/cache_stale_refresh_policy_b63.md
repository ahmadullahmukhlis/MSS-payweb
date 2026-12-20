# Support stale-on-error cache refresh with validated freshness envelopes

Stale fallback is explicit, only applies to loader exceptions, and never extends the original expiry.

Ten regression cases.

Run `pytest tests/test_cache_stale_refresh_policy.py tests/test_cache_stale_refresh_policy_b63.py`.
