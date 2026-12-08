# Bounded transactional service cleanup

Use only with approved models and trusted predicates in an existing unit of work. Preview by default; deletion participates in the caller transaction. This is a generic cleanup primitive, not automatic outbox pruning.

Run `pytest tests/test_database_transactional_outbox_cleanup.py`.
