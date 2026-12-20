# MSS PyWeb Breeze

Optional legacy-inspired lightweight authentication browser starter.

```python
from mss_pyweb_breeze import starter_router
app.include_router(starter_router(api_prefix="/api"))
```

Mount only alongside configured Auth and Fortify account endpoints, including session and CSRF protections. This package provides browser forms, not a separate authentication backend. Set recovery=False to mount login only. Never expose password-reset tokens in logs. Build with python -m build packages/breeze. Install matching core and companion wheels. Not published to PyPI.
