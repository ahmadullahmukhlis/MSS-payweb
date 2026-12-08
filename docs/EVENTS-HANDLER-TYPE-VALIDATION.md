# Validated event listener adapter

Register a synchronous typed listener on the existing Events bus. Validation failures propagate to the dispatch caller. For all-or-nothing delivery use a transactional outbox rather than relying on listener order.

Run `pytest tests/test_events_handler_type_validation.py`.
