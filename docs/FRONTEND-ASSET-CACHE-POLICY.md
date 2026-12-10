# Immutable build asset cache policy

Install only for a dedicated public content-hashed build asset path. The filename pattern alone cannot prove content immutability. Existing cache-control and cookie-setting responses are left unchanged; do not mount personalized assets under the configured prefix.

Run `pytest tests/test_frontend_asset_cache_policy.py`.
