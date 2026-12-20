# Validate recovery plans before retries and atomically scope standalone job reactivation

Standalone-only mode atomically checks handler name and failed state. Legacy group-aware mode delegates to Queue.retry and retains its separate selection/retry semantics.

Ten regression cases.

Run `pytest tests/test_queue_failed_job_recovery_plan.py tests/test_queue_failed_job_recovery_plan_b62.py`.
