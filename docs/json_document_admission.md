# Add size and shape bounded JSON document admission

Opt-in API in `pyweb.json_document_admission`. Existing defaults are unchanged.

```python
from pyweb.json_document_admission import admit_json_document
admit_json_document('{"enabled": true}', max_bytes=256)
```

## Behavior coverage
1. object root
2. array policy
3. wrong root
4. duplicate keys
5. nested duplicate
6. byte limit
7. depth limit
8. node limit
9. constant rejection
10. overflow rejection

Run: `python -m pytest tests/test_json_document_admission.py`.
