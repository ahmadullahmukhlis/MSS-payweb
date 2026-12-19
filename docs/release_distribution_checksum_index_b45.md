# Add release distribution inventory and aggregate size budgets

Existing module enhancement; review stricter validation boundaries when upgrading.

```python
distribution_checksums('dist',max_files=20,max_total_bytes=100000000)
```

## Regression contracts
1. checksum
2. sdist
3. sorted
4. ignored file
5. file cap
6. aggregate cap
7. exact aggregate
8. single cap
9. empty
10. symlink

Run `python -m pytest tests/test_release_distribution_checksum_index.py tests/test_release_distribution_checksum_index_b45.py`.
