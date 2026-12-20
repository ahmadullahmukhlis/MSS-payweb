# Add create-only and exact-length options to bounded atomic storage copies

Existing API enhancement; review stricter validation when upgrading.

```python
copy_bounded(disk,'a','b',max_bytes=4096,expected_bytes=512,overwrite=False)
```

## Regression contracts
1. copy
2. exact
3. short
4. long
5. create only
6. existing
7. empty
8. same
9. invalid
10. budget rollback

Run `pytest tests/test_storage_atomic_copy_budget_b48.py`.
