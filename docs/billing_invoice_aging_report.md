# Add bounded invoice aging summaries by currency and due-date bucket

Opt-in API; existing defaults unchanged.

```python
from pyweb.billing_invoice_aging_report import aging_report
# aging_report(invoices,as_of=date.today())
```

## Behavior contracts
1. not due
2. due today
3. first bucket
4. second bucket
5. third bucket
6. oldest bucket
7. currency separation
8. zero ignored
9. duplicate rejected
10. inventory bound

Run `python -m pytest tests/test_billing_invoice_aging_report.py`.
