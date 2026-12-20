# Add per-job queue scheduling limits with explicit actor admission

Opt-in API; existing defaults unchanged.

```python
from pyweb.queue_named_delay_policy import ScheduledAdmission, JobDelay
ScheduledAdmission(admission,{"mail":JobDelay(5,60)}).dispatch(actor,"mail",delay=10)
```

## Behavior contracts
1. allowed delay
2. minimum
3. maximum
4. too early
5. too late
6. unknown handler
7. actor denied
8. payload budget
9. session forwarded
10. boolean delay

Run `python -m pytest tests/test_queue_named_delay_policy.py`.
