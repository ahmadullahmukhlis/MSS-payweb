# Add mail privacy and recipient isolation regression assertions

Opt-in API; existing defaults unchanged.

```python
from pyweb.testing_mail_privacy_assertions import assert_mail_excludes
# Call with a RecordingMailer and synthetic forbidden markers:
# assert_mail_excludes(mailer,["private-token"])
```

## Behavior contracts
1. exact inventory
2. partial inventory
3. unexpected recipient
4. exact order
5. duplicate expectation
6. safe content
7. body exclusion
8. recipient exclusion
9. empty forbidden rejected
10. budget

Run `python -m pytest tests/test_testing_mail_privacy_assertions.py`.
