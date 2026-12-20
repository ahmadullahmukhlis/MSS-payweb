# Add bounded authorized meter summary traversal and reconciliation

Ten operations:
- `summary_ids`
- `summary_total`
- `summary_bounds`
- `iter_summary_pages`
- `collect_summaries`
- `summary_report`
- `require_complete_summaries`
- `meter_summary_report`
- `require_nonoverlap`
- `reconcile_summary_total`

Run `python -m pytest -q tests/test_meter_summary_traversal_20261217.py`. CI pending.
Each page uses existing authorized summaries. Totals are meaningful only for the same meter, customer, period and aggregation; provider data can change during traversal.
