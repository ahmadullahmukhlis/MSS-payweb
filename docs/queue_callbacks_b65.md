# Add targeted reconciliation of durable queue group callbacks

Targeted mode uses the existing group lock and settlement logic. It does not bypass authorization; callers must authorize operator actions.

Ten regression cases.

Run `pytest tests/test_queue_callbacks.py tests/test_queue_callbacks_b65.py`.
