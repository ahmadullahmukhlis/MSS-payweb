# Add strict bounded pagination resource assembly

Opt-in API in `pyweb.pagination_resource_contract`. Existing defaults are unchanged.

```python
from pyweb.pagination_resource_contract import checked_resource
checked_resource([1, 2], total=3, page=1, size=2, url="/items", serialize=str)
```

## Behavior coverage
1. first page
2. last page
3. empty inventory
4. out of range
5. invalid page type
6. page size policy
7. missing rows
8. excess rows bounded
9. no serialization on mismatch
10. preserved query

Run: `python -m pytest tests/test_pagination_resource_contract.py`.
