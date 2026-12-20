# Add strong component revision precondition header adapter

Opt-in API; existing defaults unchanged.

```python
from pyweb.reactive_revision_header_contract import require_revision_header, revision_tag
# Extract all If-Match values; perform the subsequent CAS in a transaction.
require_revision_header(['"rev-1"'],1)
```

## Behavior contracts
1. format
2. matching
3. zero revision
4. missing
5. duplicate
6. weak tag
7. wildcard
8. leading zero
9. stale revision
10. boolean rejected

Run `python -m pytest tests/test_reactive_revision_header_contract.py`.
