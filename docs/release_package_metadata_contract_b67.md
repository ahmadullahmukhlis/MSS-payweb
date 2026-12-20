# Validate bounded package metadata and required release declarations

- Accept exact byte limit
- Reject oversized metadata
- Reject boolean budget
- Reject malformed TOML
- Require project table
- Reject blank descriptions
- Check Python requirement
- Reject Python requirement mismatch
- Verify console script declarations
- Reject script declaration mismatch

Run `python -m pytest tests/test_b67_release_package_metadata_contract.py -q`. Acceptance tests added; execution pending CI.