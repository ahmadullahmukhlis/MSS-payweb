# MSS PyWeb mail

SMTP message composition and transactional queued mail. Laravel Illuminate-inspired companion distribution using the matching core.

Compose a Mail, select recipients, then call deliver(message, smtp) with an explicitly configured SMTP connection. Recipient and serialized message limits are validated before send. QueuedMail uses the existing transaction-aware queue. No connection or message is sent automatically.

Build with `python -m build packages/mail`. Install with the matching core wheel. Not yet published to PyPI. Full Laravel parity is not claimed.
