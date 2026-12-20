# Add conditional in-memory byte range response planning

Opt-in API; existing defaults unchanged.

```python
from pyweb.http_memory_range_response import bytes_response
bytes_response(b"hello", headers={"Range": "bytes=0-1"})
```

## Behavior contracts
1. full body
2. head metadata
3. partial body
4. suffix range
5. unsatisfiable
6. conditional precedence
7. if range mismatch
8. if range match
9. size limit
10. head ignores range

Run `python -m pytest tests/test_http_memory_range_response.py`.
