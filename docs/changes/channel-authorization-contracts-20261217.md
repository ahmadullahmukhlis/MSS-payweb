# Add channel policy inspection and atomic rule registration

Ten operations:
- `validate_pattern`
- `pattern_parameters`
- `render_channel`
- `channel_parameters`
- `rule_matches`
- `channel_decision`
- `require_channel`
- `authorize_channels`
- `register_batch`
- `policy_report`

Run `python -m pytest -q tests/test_channel_authorization_contracts_20261217.py`. CI pending.

Rule ambiguity is denied; diagnostics do not grant authorization. Registration is intended for startup, not concurrent mutation.
