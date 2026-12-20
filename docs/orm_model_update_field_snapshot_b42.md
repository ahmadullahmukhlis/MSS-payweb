# Harden ORM change snapshots with defensive copies and explicit field limits

Updates existing public functionality and preserves the established API for supported inputs.

```python
field_changes(model,allowed=['name','data'])
```

## Regression contracts
1. unchanged
2. previous
3. current
4. known previous
5. copy current
6. copy previous
7. hidden
8. scalar rejected
9. duplicate
10. unknown

Run `python -m pytest tests/test_orm_model_update_field_snapshot.py tests/test_orm_model_update_field_snapshot_b42.py`.
