# Add HTTP availability SLO reports with explicit incomplete-request accounting

Opt-in API; existing defaults unchanged.

```python
from pyweb.monitoring_http_slo_report import availability_report
availability_report(metrics_records,target=.999)
```

## Behavior contracts
1. success
2. server error
3. client error
4. incomplete
5. missing status
6. ratio
7. empty
8. bad status
9. bad target
10. budget

Run `python -m pytest tests/test_monitoring_http_slo_report.py`.
