# Add bounded channel retention planning and authorized cleanup reports

Ten operations:
- `validate_retention`
- `validate_result`
- `remaining_selected`
- `authorize_retention`
- `preview_retention`
- `prune_confirmed`
- `retention_summary`
- `prune_batches`
- `prune_report`
- `require_selected_deleted`

Run `python -m pytest -q tests/test_broadcast_retention_controls_20261217.py`. CI pending.

Each batch commits independently. Reauthorize on each batch. Preview is not a reservation; completion is limited to selected rows.
