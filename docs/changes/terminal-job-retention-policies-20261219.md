# Add authorized terminal job retention previews and execution safeguards

- `validate_retention`
- `retention_cutoff`
- `validate_selection`
- `retention_preview`
- `retention_report`
- `select_retention_ids`
- `execute_retention`
- `retention_result`
- `require_complete_retention`
- `execute_retention_report`

Test: `python -m pytest -q tests/test_terminal_job_retention_policies_20261219.py`. CI pending.

Only trusted operator-generated previews may be submitted; authorization must cover the entire queue. Retention uses available timestamp, not completion timestamp. This is not a secure erasure guarantee.
