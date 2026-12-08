# Per-handler pending queue age metrics

Report per-handler ready-job age from the existing durable queue. Delayed jobs are excluded. Age is measured since availability, not original creation; access should be restricted to operators.

Run `pytest tests/test_queue_pending_handler_age.py`.
