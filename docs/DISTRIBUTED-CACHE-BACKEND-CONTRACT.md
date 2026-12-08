# Cache backend compatibility contract

Run this writable compatibility probe against a dedicated test cache before deployment. Uses a random disposable key and checks default values, structured data round trip and invalidation. Does not establish distributed consistency or expiry precision.

Run `pytest tests/test_distributed_cache_backend_contract.py`.
