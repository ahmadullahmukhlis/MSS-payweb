# Add explicit UTC blackout intervals around scheduled callbacks

Opt-in API; existing defaults unchanged.

```python
from pyweb.scheduler_calendar_exclusions import CalendarGuard
from pyweb.scheduler_blackout_policy import BlackoutGuard
guard=BlackoutGuard(CalendarGuard(lambda: "ran"),[])
```

## Behavior contracts
1. before
2. inclusive start
3. exclusive end
4. offset normalized
5. merged overlap
6. reversed
7. naive
8. budget
9. callback suppressed
10. calendar composition

Run `python -m pytest tests/test_scheduler_blackout_policy.py`.
