# Add configurable Nova CSV byte limits and robust spreadsheet cell safety

Existing module enhancement; review stricter validation boundaries when upgrading.

```python
export_page(service,user,'rows',limit=100,max_bytes=100000)
```

## Regression contracts
1. scope
2. cursor
3. byte budget
4. exact budget
5. denied
6. formula
7. invisible prefix
8. negative number
9. nonfinite
10. null byte

Run `python -m pytest tests/test_nova_csv_export.py tests/test_nova_csv_export_b45.py`.
