# Add capacity reserve calculations and utilization threshold checks

Existing API enhancement. 

```python
capacity(disk,minimum_free_bytes=1048576,maximum_used_basis_points=9000)
```

## Regression contracts
1. default
2. reserve exact
3. reserve fail
4. utilization exact
5. utilization fail
6. both
7. empty
8. invalid reading
9. boolean threshold
10. invalid utilization

Run `pytest tests/test_storage_disk_capacity_probe.py tests/test_storage_disk_capacity_probe_b50.py`.
