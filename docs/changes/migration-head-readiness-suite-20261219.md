# Add bounded Alembic revision readiness and fleet comparison

- `validate_revisions`
- `current_revisions`
- `compare_revisions`
- `checked_revision_status`
- `revision_changes`
- `validate_targets`
- `fleet_status`
- `unready_targets`
- `fleet_report`
- `require_fleet_ready`

Test: `python -m pytest -q tests/test_migration_head_readiness_suite_20261219.py`. CI pending.

Read-only migration head checks; matching heads do not prove schema correctness or data integrity. Fleet inspection is sequential, not an atomic snapshot.
