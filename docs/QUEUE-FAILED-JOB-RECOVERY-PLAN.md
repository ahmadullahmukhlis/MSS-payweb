# Bounded failed-job recovery workflow

Use plan to select a bounded set of failed jobs by registered job name, then apply with explicit operator confirmation. The existing Queue.retry performs the state transition. Restrict both methods to authorized operators. Replay is non-atomic, and handlers must be idempotent.

Run `pytest tests/test_queue_failed_job_recovery_plan.py`.
