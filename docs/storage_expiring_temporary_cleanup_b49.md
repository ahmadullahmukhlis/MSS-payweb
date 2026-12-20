# Fix reserved upload cleanup and revalidate stale regular files before deletion

Existing API enhancement.

Run confirmed cleanup only on a quiescent application-controlled disk with no active uploads. Revalidation is not a guarantee against concurrent filesystem changes.

```python
cleanup_uploads(disk,older_than=86400,confirmed=False)
```

## Regression contracts
1. dry run
2. confirmed
3. fresh
4. cutoff
5. normal
6. nested
7. symlink
8. directory
9. limit
10. confirmation type

Run `pytest tests/test_storage_expiring_temporary_cleanup.py tests/test_storage_expiring_temporary_cleanup_b49.py`.
