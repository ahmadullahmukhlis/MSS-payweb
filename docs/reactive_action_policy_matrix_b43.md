# Harden reactive role policies with bounded exact role inventories

Existing module enhancement; callers retain authorization responsibility.

```python
ActionPolicy({('Counter','reset'):['admin']},load_roles)
```

## Regression contracts
1. allowed
2. denied
3. guest
4. unknown
5. string roles
6. malformed loader
7. loader skipped
8. invalid role
9. invalid key
10. role budget

Run `python -m pytest tests/test_reactive_action_policy_matrix.py tests/test_reactive_action_policy_matrix_b43.py`.
