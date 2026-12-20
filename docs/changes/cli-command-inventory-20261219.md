# Add CLI command inventory and registration policy verification

Ten implementation operations:
- `command_names`
- `command_metadata`
- `public_commands`
- `deprecated_commands`
- `missing_commands`
- `unexpected_commands`
- `undocumented_commands`
- `registration_report`
- `require_registration_policy`
- `registration_changes`

Run `python -m pytest -q tests/test_cli_command_inventory_20261219.py`. CI pending.

Inventory is limited to the supplied Click group; command discovery may invoke custom group callbacks.
