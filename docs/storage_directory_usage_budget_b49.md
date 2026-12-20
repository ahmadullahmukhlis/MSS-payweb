# Add deterministic storage directory usage and optional byte-budget truncation

Existing API enhancement.

```python
directory_usage(disk,max_files=1000,max_bytes=1048576)
```

## Regression contracts
1. all
2. file limit
3. byte limit
4. exact limit
5. zero budget
6. temporary excluded
7. symlink excluded
8. nested
9. bad directory
10. invalid budget

Run `pytest tests/test_storage_directory_usage_budget.py tests/test_storage_directory_usage_budget_b49.py`.
