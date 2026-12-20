# Bound Inertia shared providers and property counts per request

Existing module enhancement; callers retain authorization responsibility.

```python
SharedProps([lambda request: {'locale':'en'}],max_props=64)
```

## Regression contracts
1. empty
2. merge
3. request context
4. duplicate
5. reserved
6. non mapping
7. provider budget
8. prop budget
9. async provider
10. invalid budget

Run `python -m pytest tests/test_inertia_shared_prop_pipeline.py tests/test_inertia_shared_prop_pipeline_b43.py`.
