# Add ordered cache operation assertions for recording adapters

Opt-in API; existing defaults unchanged.

```python
from pyweb.testing_cache_operation_sequence import assert_cache_sequence
# With a RecordingCache instance:
# assert_cache_sequence(cache,[("get","key"),("put","key")])
```

## Behavior contracts
1. exact sequence
2. subsequence
3. wrong order
4. exact rejects extra
5. empty exact
6. empty subsequence
7. unknown operation
8. sequence budget
9. repeat count
10. record preserved

Run `python -m pytest tests/test_testing_cache_operation_sequence.py`.
