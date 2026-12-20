# Validate bounded checksum manifest inputs before reading storage

Existing API enhancement.

```python
verify(disk,manifest(disk,['a','b'],max_bytes=10000))
```

## Regression contracts
1. size
2. verify
3. change
4. dedupe
5. empty
6. exact budget
7. overflow
8. iterator budget
9. scalar
10. bad manifest

Run `pytest tests/test_storage_checksum_manifest.py tests/test_storage_checksum_manifest_b49.py`.
