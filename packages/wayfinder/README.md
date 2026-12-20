# MSS PyWeb Wayfinder

Independent distribution for generating TypeScript route builders from explicitly selected named FastAPI routes. It reuses the matching core's route and query generator.

```python
from mss_pyweb_wayfinder import export_routes
export_routes(app, names=["products.index"], output="frontend/src/routes.ts")
```

Call from a trusted build script. The destination parent must exist. Pass overwrite=True explicitly to replace existing output. No files are modified if generation or validation fails. Generated query helpers and native GET/POST forms are included. This is an alpha Python implementation, not a full Laravel Wayfinder port.

Build: `python -m build packages/wayfinder`. Install the matching core and companion wheels together. Not yet published to PyPI.
