# MSS PyWeb Pagination

An independent companion inspired by Illuminate Pagination. Combines bounded page snapshots, existing resource schemas and navigation links.

```python
from mss_pyweb_pagination import Page
page = Page(rows, total=120, page=2, per_page=20)
response = page.response(ProductResource, url="/products?sort=name")
```

The caller supplies authorized, already paginated rows and a matching total. Only declared resource fields are serialized. URLs are application-local. Empty results use page 1. Build with python -m build packages/pagination and install with matching core wheel. Not yet published to PyPI.
