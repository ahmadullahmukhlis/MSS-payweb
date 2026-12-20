# Add typed bounded query schema dependency for FastAPI routes

Opt-in API; existing defaults unchanged.

```python
from pyweb.api_typed_query_dependency import QueryField, typed_query
dependency = typed_query({"page": QueryField(int, required=True)})
```

## Behavior contracts
1. integer conversion
2. repeated values
3. missing required
4. unknown key
5. duplicate scalar
6. invalid integer
7. blank rejected
8. optional blank
9. value budget
10. pair budget

Run `python -m pytest tests/test_api_typed_query_dependency.py`.
