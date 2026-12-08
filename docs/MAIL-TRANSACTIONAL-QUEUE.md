# Transactional queued mail delivery

Wrap existing Mailer and Queue. Dispatch with the domain session for transaction-bound enqueue. SMTP is at-least-once on retries and may deliver duplicates. Restrict recipients and rate limit at the application layer. Protect sensitive queued payloads.

Run `pytest tests/test_mail_transactional_queue.py`.
