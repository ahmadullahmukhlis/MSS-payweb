# Add exact-length verified storage uploads and atomic no-overwrite option

Existing module enhancement; review stricter validation boundaries when upgrading.

```python
put_verified(storage,name,chunks,digest,max_bytes=1024,expected_bytes=512,overwrite=False)
```

## Regression contracts
1. success
2. multi chunk
3. short rollback
4. long rollback
5. digest rollback
6. no overwrite
7. new no overwrite
8. invalid chunk
9. invalid expected
10. byte cap

Run `python -m pytest tests/test_storage_upload_digest_validation.py tests/test_storage_upload_digest_validation_b45.py`.
