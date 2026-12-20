# Add stable unit-vector normalization for embedding similarity workloads

Opt-in API; existing defaults unchanged.

```python
from pyweb.ai_vector_unit_normalization import unit_vector, unit_cosine
unit_cosine([3,4],[4,3],dimension=2)
```

## Behavior contracts
1. unit norm
2. large magnitudes
3. tiny magnitudes
4. zero rejected
5. dimension
6. nonfinite
7. boolean
8. minimum norm
9. orthogonal
10. opposite

Run `python -m pytest tests/test_ai_vector_unit_normalization.py`.
