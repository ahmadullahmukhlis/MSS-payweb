# Harden foreign-key action schema validation and explicit default semantics

Updates existing framework functionality. New optional parameters preserve the default calling convention.

```python
verify_actions(db,'child',{('parent_id',):{'ondelete':'CASCADE'}})
```

## Regression contracts
1. delete cascade
2. update set null
3. case insensitive
4. default action
5. mismatch
6. unknown column
7. unknown action
8. unknown option
9. empty actions
10. duplicate columns

Run `python -m pytest tests/test_database_foreign_key_action_contract.py tests/test_database_foreign_key_action_contract_b42.py`.
