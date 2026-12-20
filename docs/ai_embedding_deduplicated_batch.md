# Add deduplicated embedding batches with ordered dimension validation

Opt-in API; existing defaults unchanged.

```python
from pyweb.ai_embedding_deduplicated_batch import embed_unique
embed_unique(batch_provider,["first","first","second"],dimension=768)
```

## Behavior contracts
1. ordered
2. deduplicated
3. independent copies
4. empty
5. blank
6. byte budget
7. count budget
8. dimension
9. nonfinite
10. count mismatch

Run `python -m pytest tests/test_ai_embedding_deduplicated_batch.py`.
