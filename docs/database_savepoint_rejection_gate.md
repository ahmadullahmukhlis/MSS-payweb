# Add atomic rejection-threshold gates for savepoint import batches

Opt-in API; existing defaults unchanged.

```python
from pyweb.database_savepoint_rejection_gate import gated_batch
# Call inside an active transaction; handle BatchRejected at the caller.
# gated_batch(session, rows, insert_row, max_rejected=2)
```

## Behavior contracts
1. all accepted
2. allowed rejection
3. threshold rollback
4. prior work preserved
5. report rows
6. exception report
7. empty batch
8. input limit
9. bad threshold
10. unexpected handler error

Run `python -m pytest tests/test_database_savepoint_rejection_gate.py`.
