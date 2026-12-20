# Harden mail composition attachment budgets and recipient admission

Existing API enhancement.

```python
Mail(sender,subject,max_attachment_bytes=1048576).attach('a.txt',data)
```

## Regression contracts
1. attachment exact
2. aggregate cap
3. zero budget
4. budget type
5. invalid media type
6. recipient cap
7. bcc cap
8. priority bool
9. recipient control
10. bcc privacy

Run `pytest tests/test_mail_composition_b48.py`.
