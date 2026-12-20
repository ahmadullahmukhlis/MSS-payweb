# Add paired retrieval evaluation and explicit metric regression gates

Opt-in API; existing defaults unchanged.

```python
from pyweb.ai_retrieval_regression_gate import compare_retrieval
# compare_retrieval(cases,baseline_search,candidate_search,k=5)
```

## Behavior contracts
1. unchanged
2. regression
3. improvement
4. failed metrics
5. tolerance
6. bad tolerance
7. empty cases
8. empty labels
9. case budget
10. reusable labels

Run `python -m pytest tests/test_ai_retrieval_regression_gate.py`.
