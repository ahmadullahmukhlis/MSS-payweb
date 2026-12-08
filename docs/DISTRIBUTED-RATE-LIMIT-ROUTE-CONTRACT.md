# Shared rate limit route adapter

Mount a dependency using a trusted request identity callback and an allow-compatible rate limiter. For distributed enforcement use a shared backend with the appropriate adapter signature. Never trust arbitrary forwarded IP headers.

Run `pytest tests/test_distributed_rate_limit_route_contract.py`.
