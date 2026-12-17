# Reject malformed production CORS and database settings

Hardens existing public APIs; ten targeted regression/acceptance cases cover the updated behavior and compatibility.

Run `python -m pytest -q tests/test_config_runtime_validation_contracts_20261217.py`.
