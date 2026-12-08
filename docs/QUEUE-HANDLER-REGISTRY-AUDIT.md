# Queue handler registration audit

Compare outstanding SQL jobs with the current worker registration. A missing handler may be intentional in specialized workers; use the report to diagnose deployments rather than automatically deleting jobs.

Run `pytest tests/test_queue_handler_registry_audit.py`.
