# Parse Cache-Control quoted directive values safely

This change hardens existing public APIs; it is not a new Laravel subsystem. The companion test file defines ten regression/acceptance cases.

Run `python -m pytest -q tests/test_http_cache_policy_contracts_20261217.py`.
