# Add validated aggregation of process latency histogram snapshots

Opt-in API; existing defaults unchanged.

```python
from pyweb.monitoring_histogram_merge import merge_histograms
merge_histograms([worker_snapshot_a,worker_snapshot_b])
```

## Behavior contracts
1. merge counts
2. merge sum
3. empty samples
4. single
5. mismatch
6. nonmonotonic
7. wrong count
8. nonfinite
9. empty inventory
10. bounded

Run `python -m pytest tests/test_monitoring_histogram_merge.py`.
