# Bounded Inertia prop loader invocation

Wrap a trusted iterable loader in a lazy Inertia prop. Bounds collected item count; query execution and item byte size require separate limits.

Run `pytest tests/test_inertia_lazy_prop_item_budget.py`.
