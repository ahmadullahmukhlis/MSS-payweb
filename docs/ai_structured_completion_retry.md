# Add bounded schema-validation retry for structured completions

Opt-in API; existing defaults unchanged.

```python
from pyweb.ai_structured_completion_retry import complete_with_retry
# complete_with_retry(provider,messages,StrictSchema,attempts=2)
# Each retry can incur additional provider charges.
```

## Behavior contracts
1. first success
2. retry json
3. retry type
4. retry extra
5. exhausted
6. attempt limit
7. transport error
8. provider value error
9. oversized result
10. invalid attempts

Run `python -m pytest tests/test_ai_structured_completion_retry.py`.
