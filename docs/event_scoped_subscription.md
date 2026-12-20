# Add context-managed temporary priority event subscriptions

Opt-in API; existing defaults unchanged.

```python
from pyweb.event_listener_priorities import PriorityEvents
from pyweb.event_scoped_subscription import Subscription, scoped_subscriptions
bus=PriorityEvents()
with scoped_subscriptions(bus,[Subscription("updated",print)]):
    bus.dispatch("updated",1)
```

## Behavior contracts
1. scope delivery
2. scope cleanup
3. exception cleanup
4. permanent preserved
5. priority order
6. once
7. invalid atomic
8. bounded
9. tokens
10. nested

Run `python -m pytest tests/test_event_scoped_subscription.py`.
