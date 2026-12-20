# Add strict console entrypoint inventory verification

- Verify exact manifest
- Reject unexpected scripts
- Preserve subset compatibility
- Ignore non-console groups
- Bound installed inventory
- Reject malformed manifest
- Validate distribution name
- Reject blank targets
- Reject nonboolean exact policy
- Reject duplicate scripts

Run `python -m pytest tests/test_b66_release_console_entrypoint_contract.py -q`. Review stricter input contracts before deployment.
