# Add typed broadcast channel addressing and authorization workflows

Ten operations:
- `validate_identity`
- `private_channel`
- `public_channel`
- `parse_channel`
- `matches`
- `authorize_channel`
- `require_channel`
- `channels`
- `authorized_channels`
- `with_namespace`

Run `python -m pytest -q tests/test_distributed_channel_addressing_20261217.py`. CI pending.

Channel names alone do not confer access. Policy callbacks must authenticate and authorize the actor.
