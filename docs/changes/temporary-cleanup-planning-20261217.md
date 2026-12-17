# Add bounded temporary upload cleanup planning and reporting

Ten operations:
- `validate_cleanup_policy`
- `cleanup_cutoff`
- `temporary_name`
- `inspect_candidate`
- `cleanup_preview`
- `cleanup_summary`
- `unchanged_candidates`
- `cleanup_changes`
- `select_cleanup_budget`
- `require_complete_preview`

Run `python -m pytest -q tests/test_temporary_cleanup_planning_20261217.py`. CI pending.

New operations are read-only planning; recheck under a trusted writer lock before deletion. Existing cleanup enumeration is not a consistent snapshot and assumes trusted storage paths.
