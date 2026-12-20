# Add bounded Inertia prop projection with explicit optional fields

Existing module enhancement; callers retain authorization responsibility.

```python
project_props(record,['id'],optional=['label'])
```

## Regression contracts
1. required
2. missing
3. optional missing
4. optional null
5. exclude other
6. order
7. reserved
8. overlap
9. scalar
10. budget

Run `python -m pytest tests/test_inertia_page_prop_projection.py tests/test_inertia_page_prop_projection_b43.py`.
