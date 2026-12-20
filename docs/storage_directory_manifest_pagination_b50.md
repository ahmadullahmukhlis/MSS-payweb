# Add scoped directory inventory pages with recursion and prefix filters

Existing API enhancement. 

```python
inventory_page(disk,'documents',recursive=False,limit=100)
```

## Regression contracts
1. all
2. first page
3. after
4. terminal
5. prefix
6. nonrecursive
7. subdirectory
8. metadata
9. invalid cursor
10. invalid recursion

Run `pytest tests/test_storage_directory_manifest_pagination.py tests/test_storage_directory_manifest_pagination_b50.py`.
