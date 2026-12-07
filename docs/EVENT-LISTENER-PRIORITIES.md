# Priority and one-shot event listeners

PriorityEvents is a compatible in-process listen/dispatch adapter for the existing Events interface. Higher priorities execute first, ties preserve registration order, and one-shot subscriptions are consumed when dispatch snapshots them. Exceptions stop dispatch; this is not durable delivery.

Run `pytest tests/test_event_listener_priorities.py`.
