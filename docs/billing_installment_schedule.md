# Add exact minor-unit installment schedules with calendar due dates

Opt-in API; existing defaults unchanged.

```python
from datetime import date
from pyweb.billing_installment_schedule import installment_schedule
installment_schedule(10000, "AFN", date(2027,1,31), 3)
```

## Behavior contracts
1. conserves total
2. remainder distribution
3. month end anchor
4. interval
5. currency normalization
6. sequence
7. minimum
8. invalid currency
9. count limit
10. due total

Run `python -m pytest tests/test_billing_installment_schedule.py`.
