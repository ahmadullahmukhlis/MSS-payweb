# Add bounded completion usage aggregation by model

Opt-in API; existing defaults unchanged.

```python
from pyweb.ai_usage_model_aggregation import aggregate_usage
# aggregate_usage(completion_results)
```

## Behavior contracts
1. empty
2. call count
3. input sum
4. output sum
5. model separation
6. global total
7. privacy
8. invalid total
9. record budget
10. model budget

Run `python -m pytest tests/test_ai_usage_model_aggregation.py`.
