# Harden bulk cache loading with bounded key admission and exact miss contracts

Existing module enhancement. Review new validation boundaries when upgrading.

```python
bulk.get_many(['a','b'],loader,ttl=60)
```

## Regression contracts
1. empty
2. deduplicated
3. null hit
4. miss order
5. ttl forwarded
6. incomplete no write
7. extra key
8. scalar
9. unhashable
10. raw budget

Run `python -m pytest tests/test_cache_bulk_read_through.py tests/test_cache_bulk_read_through_b43.py`.
