# Harden HTTP method and status validation

This change hardens existing public APIs; it is not a new Laravel subsystem. The companion test file defines ten regression/acceptance cases.

Run `python -m pytest -q tests/test_http_methods_contracts_20261217.py`.
