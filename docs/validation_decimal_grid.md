# Add exact bounded decimal grid validation

Opt-in API in `pyweb.validation_decimal_grid`. Existing defaults are unchanged.

```python
from pyweb.validation_decimal_grid import on_grid
on_grid("0.3", minimum="0.1", maximum="0.9", step="0.2")
```

## Behavior coverage
1. lower boundary
2. upper boundary
3. off grid
4. below minimum
5. above maximum
6. explicit anchor
7. zero step
8. reversed limits
9. float rejection
10. precision budget

Run: `python -m pytest tests/test_validation_decimal_grid.py`.
