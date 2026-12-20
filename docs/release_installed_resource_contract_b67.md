# Verify installed package resources against a bounded checksum manifest

- Verify resource checksum
- Return deterministic order
- Detect modified resources
- Reject missing resources
- Reject traversal paths
- Reject noncanonical resource aliases
- Validate checksum format
- Enforce resource count budget
- Accept exact aggregate byte limit
- Reject aggregate byte overage

Run `python -m pytest tests/test_b67_release_installed_resource_contract.py -q`. Acceptance tests added; execution pending CI.