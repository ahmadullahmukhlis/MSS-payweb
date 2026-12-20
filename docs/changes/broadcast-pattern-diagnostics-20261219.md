# Add bounded channel pattern registration and ambiguity diagnostics

- `validate_channel`
- `validate_pattern`
- `matching_rules`
- `match_report`
- `register_checked`
- `compile_policy`
- `authorize_channel`
- `require_channel`
- `ambiguous_channels`
- `require_unambiguous`

Test: `python -m pytest -q tests/test_broadcast_pattern_diagnostics_20261219.py`. CI pending.

Configure at startup. Ambiguity diagnostics cover supplied channel examples, not exhaustive pattern intersection.
