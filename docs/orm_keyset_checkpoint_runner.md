# Add bounded checkpoint-aware ORM keyset batch processing

Opt-in API; existing defaults unchanged.

```python
from pyweb.orm_keyset_checkpoint_runner import run_checkpointed
# Handlers and checkpoint writers must define their own transaction/idempotency policy.
# run_checkpointed(Model,session,handle_rows,save_checkpoint,after=previous_key)
```

## Behavior contracts
1. all rows
2. page count
3. last key
4. page limit
5. resume
6. empty resume
7. predicates
8. ordered callbacks
9. handler failure no checkpoint
10. invalid page budget

Run `python -m pytest tests/test_orm_keyset_checkpoint_runner.py`.
