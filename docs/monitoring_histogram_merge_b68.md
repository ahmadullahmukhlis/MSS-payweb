# Report merged histogram bucket counts and bounded quantile estimates

- Report merged sample count
- Compute disjoint bucket counts
- Compute mean duration
- Estimate lower quantile upper bound
- Estimate middle quantile upper bound
- Represent overflow quantiles
- Handle empty histograms
- Reject zero quantiles
- Reject boolean quantiles
- Reject duplicate quantiles

Run `python -m pytest tests/test_b68_monitoring_histogram_merge.py -q`. Acceptance tests added; execution pending CI.