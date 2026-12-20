# Add queue handler coverage and orphan job diagnostics

Ten operations:
- `registered_names`
- `has_handler`
- `missing_handlers`
- `require_handlers`
- `unused_handlers`
- `registry_coverage`
- `orphan_job_count`
- `orphan_handler_names`
- `orphan_registry_report`
- `registry_ready`

Run `python -m pytest -q tests/test_queue_registry_coverage_20261217.py`. CI pending.
Orphan counts describe only the bounded handler sample, not necessarily the entire queue.
