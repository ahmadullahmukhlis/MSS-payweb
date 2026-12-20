# MSS PyWeb Inertia

Independent server adapter for the existing Inertia v2 subset, with explicit page registration.

```python
from mss_pyweb_inertia import Inertia, PageRouter
pages = PageRouter(Inertia())
pages.page("/products", "Products/Index", name="products.index",
           props=lambda request: {"products": []})
app.include_router(pages.router)
```

Use trusted synchronous request-scoped prop loaders. Authorization dependencies must raise on denial (a False return value alone does not deny access). Existing React, Vue and Svelte demonstration installers are available; this package is not complete Inertia protocol parity. Build with python -m build packages/inertia. Install the matching core and companion wheels. Not yet published to PyPI.
