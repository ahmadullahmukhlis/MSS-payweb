# Add strict hostname allowlist management and guard installation

Ten operations:
- `normalize_hostname`
- `normalize_pattern`
- `normalize_hosts`
- `host_matches`
- `host_allowed`
- `require_host`
- `host_report`
- `host_changes`
- `install_strict_host_guard`
- `host_policy_report`

Run `python -m pytest -q tests/test_trusted_host_contracts_20261217.py`. CI pending.

DNS hostname policies are not network egress controls or authentication; wildcard choices require operator review. Standalone helpers accept bare DNS names, not full Host values with ports.
