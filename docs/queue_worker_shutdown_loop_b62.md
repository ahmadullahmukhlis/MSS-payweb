# Add bounded worker shutdown budgets and strict idle policy

Limits stop between polls, not during an executing handler. Existing unlimited behavior is retained when no budgets are supplied.

Ten regression cases cover normal, boundary and failure behavior.

Run `pytest tests/test_queue_worker_shutdown_loop.py tests/test_queue_worker_shutdown_loop_b62.py`.
