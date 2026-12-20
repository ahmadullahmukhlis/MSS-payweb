# Validate source distribution manifests and optional forbidden paths

- Allow absent forbidden files
- Reject forbidden files
- Reject conflicting policies
- Reject root-level files
- Reject noncanonical archive names
- Support generator manifests
- Reject scalar manifests
- Reject traversal manifest paths
- Validate member budget type
- Validate byte budget

Run `python -m pytest tests/test_b68_release_sdist_content_contract.py -q`. Acceptance tests added; execution pending CI.