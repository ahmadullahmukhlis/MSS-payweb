# Add fail-closed HTTPS scheme policy and narrow health exemptions

- `validate_exemptions`
- `secure_scheme`
- `health_exempt`
- `scheme_decision`
- `https_required_response`
- `StrictHTTPS`
- `install_strict_https`
- `scope_report`
- `require_secure_scopes`
- `exemption_changes`

Test: `python -m pytest -q tests/test_https_proxy_scope_hardening_20261219.py`. CI pending.

The ASGI scheme must come from a trusted server/proxy configuration. Forwarded headers are intentionally ignored here. Health exemptions require genuinely public endpoints. Replace existing HTTPS middleware rather than stacking.
