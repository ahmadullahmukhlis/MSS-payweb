# Add relative performance regression gates for benchmark reports

Opt-in API; existing defaults unchanged.

```python
from pyweb.monitoring_benchmark_relative_gate import compare_benchmarks
compare_benchmarks(baseline,candidate,max_ratio=1.1)
```

## Behavior contracts
1. unchanged
2. improvement
3. median regression
4. tail regression
5. noise allowance
6. sample mismatch
7. invalid order
8. nan
9. bad ratio
10. negative noise

Run `python -m pytest tests/test_monitoring_benchmark_relative_gate.py`.
