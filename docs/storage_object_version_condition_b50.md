# Validate conditional object replacement and bound snapshot hashing

Existing API enhancement. All writers must share the same lock; this is not distributed compare-and-swap.

```python
replace_if_digest(disk,name,data,etag,lock=shared_lock,max_bytes=1048576)
```

## Regression contracts
1. match
2. stale
3. uppercase
4. invalid digest
5. new budget
6. old budget
7. exact budget
8. empty
9. invalid type
10. invalid limit

Run `pytest tests/test_storage_object_version_condition.py tests/test_storage_object_version_condition_b50.py`.
