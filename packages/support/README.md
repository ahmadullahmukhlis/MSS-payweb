# MSS PyWeb Support

Illuminate Support-inspired companion providing fluent collections, lazy collections, nested data lookup and string helpers. The package exposes the matching framework implementations and adds bounded iterable materialization.

```python
from mss_pyweb_support import collect_bounded, Str
values = collect_bounded(range(100), maximum=100).filter(lambda n: n % 2 == 0)
assert Str.snake("Product Name") == "product_name"
```

The budget bounds item count, not object memory size or iterator execution time. Use trusted iterators and callbacks. Build with `python -m build packages/support` and install with the matching core wheel. Not published to PyPI. Full Illuminate Support parity is not claimed.
