# Add migration revision inventory and readiness diagnostics

Ten operations:
- `validate_revisions`
- `deployed_revisions`
- `missing_revisions`
- `unexpected_revisions`
- `revision_matches`
- `revision_changes`
- `revision_summary`
- `revision_report`
- `require_revision_report`
- `revision_ready`

Run `python -m pytest -q tests/test_migration_revision_inspection_20261217.py`. CI pending.
