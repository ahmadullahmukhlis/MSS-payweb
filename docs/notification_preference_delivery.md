# Add recipient preference-aware notification delivery

Opt-in API; existing defaults unchanged.

```python
from pyweb.notification_preference_delivery import deliver_preferred
# Supply trusted recipient preferences and server-selected mandatory channels.
deliver_preferred({"mail": print}, "recipient", "message", ["mail"], {"mail": True})
```

## Behavior contracts
1. explicit opt in
2. default deny
3. opt out
4. mandatory override
5. deduplication
6. requested order
7. unknown channel
8. invalid preference
9. unrequested mandatory
10. dispatch selected only

Run `python -m pytest tests/test_notification_preference_delivery.py`.
