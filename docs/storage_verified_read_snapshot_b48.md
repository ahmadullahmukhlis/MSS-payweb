# Verify bounded storage snapshots with exact expected length and partial-read handling

Existing API enhancement; review stricter validation when upgrading.

```python
verified_read(disk,name,digest,expected_bytes=512)
```

## Regression contracts
1. verified
2. exact
3. empty
4. short
5. long
6. digest
7. byte cap
8. partial read
9. cleanup
10. invalid length

Run `pytest tests/test_storage_verified_read_snapshot_b48.py`.
