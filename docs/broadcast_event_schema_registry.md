# Add named broadcast event payload contracts before publication

Opt-in API; existing defaults unchanged.

```python
from pyweb.broadcast_event_schema_registry import EventSchemas
# Authorize channel and actor before invoking publish.
# EventSchemas({"updated":{"id":int}}).publish(transport,channel,"updated",{"id":1})
```

## Behavior contracts
1. valid payload
2. channel
3. event
4. missing field
5. extra field
6. wrong type
7. boolean not integer
8. unknown event
9. byte budget
10. invalid schema

Run `python -m pytest tests/test_broadcast_event_schema_registry.py`.
