# Report scoped container initialization with deterministic inventory filters

Existing module enhancement; review stricter validation boundaries.

```python
binding_inventory(container,lifetime='scoped',initialized=True)
```

## Regression contracts
1. order
2. singleton
3. scoped
4. scope exit
5. transient
6. instance
7. uninitialized
8. no factory
9. invalid lifetime
10. invalid filter

Run `python -m pytest tests/test_container_binding_lifetime_inventory.py tests/test_container_binding_lifetime_inventory_b46.py`.
