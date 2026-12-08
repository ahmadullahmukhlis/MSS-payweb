# Queue dispatch recording test adapter

Inject this fake into tests of nontransactional queue producers. Records dispatches without workers and refuses transaction-bound operations rather than pretending to reproduce rollback behavior.

Run `pytest tests/test_queue_test_dispatch_recorder.py`.
