# Verify embedding inventory fingerprints and metadata

- Exact manifest verification
- Order-independent verification
- Empty manifest handling
- Detect text modifications
- Detect vector modifications
- Detect missing records
- Validate digest format
- Reject boolean record counts
- Validate expected dimensions
- Enforce inventory budget

Run `python -m pytest tests/test_b67_ai_embedding_inventory_digest.py -q`. Acceptance tests added; execution pending CI.