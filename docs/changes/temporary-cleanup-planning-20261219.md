# Add authorized temporary file cleanup previews and guarded execution

- `validate_cleanup_policy`
- `cleanup_cutoff`
- `temporary_name`
- `cleanup_preview`
- `preview_names`
- `preview_bytes`
- `cleanup_report`
- `authorized_preview`
- `same_candidate`
- `execute_preview`

Test: `python -m pytest -q tests/test_temporary_cleanup_planning_20261219.py`. CI pending.

Use only trusted operator-generated previews, a private stable storage root and a shared lock respected by upload writers; no protection from external filesystem races. Confirmation is not authorization.
