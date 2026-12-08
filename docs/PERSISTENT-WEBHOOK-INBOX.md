# Transactional webhook inbox deduplication

Authenticate the webhook signature before calling consume. Create InboxEvent table via migration. Domain changes must use the same session so exceptions roll back the inbox claim. Concurrent duplicate claims may raise IntegrityError; retry using a fresh transaction. This does not guarantee exactly-once external effects.

Run `pytest tests/test_persistent_webhook_inbox.py`.
