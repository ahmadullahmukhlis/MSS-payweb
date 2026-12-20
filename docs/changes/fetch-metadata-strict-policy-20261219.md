# Add configurable fetch metadata enforcement and decision diagnostics

- `validate_sites`
- `safe_method`
- `fetch_site`
- `fetch_decision`
- `require_fetch`
- `strict_fetch_guard`
- `fetch_mode`
- `require_fetch_modes`
- `strict_fetch_mode_guard`
- `fetch_policy_report`

Run `python -m pytest -q tests/test_fetch_metadata_strict_policy_20261219.py`. CI pending.

Fetch metadata is defense in depth, not authentication or CSRF protection. Strict mode rejects older or nonbrowser clients without metadata. Safe methods must not mutate state.
