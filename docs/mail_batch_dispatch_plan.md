# Add validated mail batch dispatch plans with explicit size budgets

Opt-in API; existing defaults unchanged.

```python
from pyweb.mail_batch_dispatch_plan import MailItem, prepare_mail_batch
messages=prepare_mail_batch("sender@example.com",[MailItem("user@example.com","Hello","Welcome")])
```

## Behavior contracts
1. one mail
2. subject
3. body
4. independent recipients
5. duplicate recipient
6. header injection
7. invalid body
8. byte budget
9. count budget
10. empty batch

Run `python -m pytest tests/test_mail_batch_dispatch_plan.py`.
