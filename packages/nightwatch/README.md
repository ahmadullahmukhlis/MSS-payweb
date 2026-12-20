# MSS PyWeb Nightwatch

Local request-health monitoring based on the core's diagnostic ledger. This is not Laravel's hosted Nightwatch service and does not offer a hosted ingestion or tracing platform.

```python
from mss_pyweb_nightwatch import Monitor, Policy
monitor = Monitor(db, policy=Policy(minimum=20), notify=lambda event: print(event))
monitor.poll()
```

Enable the core diagnostics and run its migrations first. Call poll from an application-owned scheduler. Callbacks receive aggregate alert transitions only. Insufficient samples preserve prior state. State is process-local and not durable across restarts; run a single monitor instance or supply external deduplication. No network transport is configured automatically. Callback failures propagate and failed notifications can be retried.

Build: `python -m build packages/nightwatch`. Install with the matching core wheel. Not yet published to PyPI.
