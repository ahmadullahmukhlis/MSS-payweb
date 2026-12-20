# Add scoped rate-limit identity contracts and composable dependencies

Ten operations:
- `validate_namespace`
- `validate_identity`
- `scoped_key`
- `rate_decision`
- `require_allowed`
- `strict_limit_dependency`
- `compose_identities`
- `validate_policies`
- `multi_limit_dependency`
- `policy_names`

Run `python -m pytest -q tests/test_rate_limit_route_policies_20261217.py`. CI pending.

New policies use hashed identities and therefore independent counters from existing raw-key dependencies. Limiters must be thread-safe. Multi-policy checks consume earlier counters even when later checks deny.
