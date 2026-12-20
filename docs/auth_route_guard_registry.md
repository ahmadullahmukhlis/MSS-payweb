# Add named authentication guard profiles for route dependencies

Opt-in API; existing defaults unchanged.

```python
from pyweb.auth_route_guard_registry import GuardProfiles
# profiles=GuardProfiles(manager,{"api":["api"]})
# Use Depends(profiles.dependency("api")) on FastAPI routes.
```

## Behavior contracts
1. required
2. missing
3. optional
4. guest
5. guest denied
6. ordered fallback
7. no implicit fallback
8. unknown profile
9. invalid mode
10. unknown guard

Run `python -m pytest tests/test_auth_route_guard_registry.py`.
