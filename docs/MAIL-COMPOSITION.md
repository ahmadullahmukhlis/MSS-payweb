# mail-composition

Composable MIME messages compatible with an application-owned SMTP connection. BCC is envelope-only; HTML must be trusted or escaped. External SMTP delivery is not tested.

- `to`
- `cc`
- `bcc`
- `reply_to`
- `html`
- `attach`
- `message_id`
- `priority`
- `recipients`
- `as_bytes`
- `send`
- `preview`

Run `python -m pytest -q tests/test_mail_composition.py`. Tests have not been executed in this session.
