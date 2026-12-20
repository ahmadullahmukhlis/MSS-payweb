# Add named exact HTTPS redirect destinations with query admission

Opt-in API; existing defaults unchanged. Use server-defined policy configuration.

```python
from pyweb.security_redirect_origin_policy import RedirectPolicy
from pyweb.security_named_redirect_destinations import RedirectDestinations
links=RedirectDestinations(RedirectPolicy(["https://example.com"]),{"receipt":("https://example.com/receipt",("id",))})
links.resolve("receipt",{"id":"123"})
```

## Behavior contracts
1. fixed destination
2. query value
3. query order
4. unknown name
5. unknown parameter
6. non string
7. header controls
8. foreign origin
9. dot segment
10. embedded query

Run `python -m pytest tests/test_security_named_redirect_destinations.py`.
