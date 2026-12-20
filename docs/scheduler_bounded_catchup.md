# Add deterministic bounded missed-slot planning for periodic jobs

Opt-in API; existing defaults unchanged.

```python
from pyweb.scheduler_bounded_catchup import catchup_plan
catchup_plan("job",last_slot=0,now=35,period=10,maximum=2)
```

## Behavior contracts
1. missed slots
2. next slot
3. no missed
4. exact boundary
5. latest limit
6. oldest limit
7. skipped count
8. invalid period
9. future watermark
10. jitter never future

Run `python -m pytest tests/test_scheduler_bounded_catchup.py`.
