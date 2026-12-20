# Add canonical channel parsing and authorized routing operations

- `validate_identity`
- `parse_channel`
- `private_channel`
- `public_channel`
- `require_private_channel`
- `authorize_private`
- `require_authorized`
- `channel_batch`
- `publish_private`
- `channel_report`

Test: `python -m pytest -q tests/test_distributed_channel_routing_20261219.py`. CI pending.

Private naming does not itself enforce subscriber authorization.
