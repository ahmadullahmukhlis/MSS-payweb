# Detect newly required OpenAPI inputs and removed response codes

- New required parameters
- Ignore optional parameters
- Detect optional-to-required transition
- Unchanged required parameters
- Path-level inheritance
- Operation-level overrides
- Removed response codes
- New required request bodies
- Explicit reference limitation
- Preserve removed-operation detection

Run `python -m pytest tests/test_b69_frontend_api_contract_breaking_diff.py -q`. Tests added; execution pending CI.
