# Add ordered database index prefix coverage reports

Opt-in API; existing defaults unchanged.

```python
from pyweb.database_index_prefix_coverage import index_coverage
index_coverage(db,"orders",{"tenant_lookup":["tenant","state"]})
```

## Behavior contracts
1. leading column
2. exact prefix
3. nonleading
4. reverse order
5. too long
6. mixed requirements
7. duplicate columns
8. empty prefix
9. empty policy
10. unknown table

Run `python -m pytest tests/test_database_index_prefix_coverage.py`.
