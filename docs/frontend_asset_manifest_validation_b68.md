# Validate bounded iterative frontend dependency manifests

- Handle cyclic dependencies
- Handle deep dependency graphs without recursion
- Traverse dynamic imports
- Enforce visited-entry budget
- Enforce aggregate edge budget
- Reject scalar asset inventories
- Reject invalid dependency names
- Reject scalar entry names
- Reject traversal paths
- Reject control characters

Run `python -m pytest tests/test_b68_frontend_asset_manifest_validation.py -q`. Acceptance tests added; execution pending CI.