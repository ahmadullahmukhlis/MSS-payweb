# Harden reactive revision actions with bounded counters and callback validation

Existing module enhancement; callers retain authorization responsibility.

```python
revisioned_action(load_revision,apply_atomic_update)
```

## Regression contracts
1. zero
2. increment
3. conflict
4. boolean
5. negative
6. overflow
7. invalid callbacks
8. missing revision
9. cas failure
10. cas arguments

Run `python -m pytest tests/test_reactive_component_state_revision.py tests/test_reactive_component_state_revision_b43.py`.
