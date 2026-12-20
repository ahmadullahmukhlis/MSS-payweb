# Add owner-authorized saved card expiry diagnostics and bounded inventory

- `validate_month`
- `card_metadata`
- `months_remaining`
- `expiry_status`
- `expiry_metadata`
- `validate_card_page`
- `collect_card_metadata`
- `expiry_report`
- `card_inventory_report`
- `require_complete_cards`

Test: `python -m pytest -q tests/test_saved_card_expiry_inventory_20261219.py`. CI pending.

Read-only inventory; expiry month is valid through month end. Provider pages are not snapshot-consistent. Card ownership is enforced by the existing cards method.
