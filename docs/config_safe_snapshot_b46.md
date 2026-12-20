# Enforce strict duplicate-free bounded configuration snapshot round trips

Existing module enhancement; review stricter validation boundaries.

```python
save(settings,'config.json')
```

## Regression contracts
1. roundtrip
2. secret omission
3. runtime database
4. duplicate
5. nonobject
6. bad debug
7. read budget
8. write budget atomic
9. invalid utf8
10. origins roundtrip

Run `python -m pytest tests/test_config_safe_snapshot.py tests/test_config_safe_snapshot_b46.py`.
