# Add explicit notification template context admission

Opt-in API; existing defaults unchanged.

```python
from pyweb.notification_template_catalog import NotificationCatalog
from pyweb.notification_template_context_contract import ContextField, render_checked
render_checked(NotificationCatalog({("greet","en"):"Hi {{ name }}"}),"greet","en",{"name":"A"},{"name":ContextField()})
```

## Behavior contracts
1. valid context
2. html escaping
3. required context
4. unknown context
5. strict type
6. optional field
7. utf8 limit
8. output limit
9. nonfinite
10. boolean not integer

Run `python -m pytest tests/test_notification_template_context_contract.py`.
