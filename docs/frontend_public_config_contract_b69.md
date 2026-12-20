# Add bounded public configuration export with immutable digest manifest

- Count exported keys
- Report UTF-8 byte length
- Deterministic serialization
- Exclude private values
- Verify expected digest
- Detect digest mismatch
- Bound key count
- Reject duplicates
- Reject scalar inventories
- Bound output bytes

Run `python -m pytest tests/test_b69_frontend_public_config_contract.py -q`. Tests added; execution pending CI.
