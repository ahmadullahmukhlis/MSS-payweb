# Add strict search import acknowledgement and repair checkpoint regression fixture

Existing module enhancement; use trusted application callbacks.

```python
import_checkpoint(importer,principal,limit=100,wait=confirm_task,require_ack=True)
```

## Regression contracts
1. valid cursor
2. terminal batch
3. empty
4. stale
5. short cursor
6. negative ack
7. legacy wait
8. strict ack
9. strict success
10. invalid task

Run `python -m pytest tests/test_scout_import_checkpoint_b45.py`.
