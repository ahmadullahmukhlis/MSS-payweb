# Calendar exclusion wrapper for scheduled jobs

Wrap a callback registered with Scheduler or DistributedScheduler in CalendarGuard to apply local weekday and holiday exclusions. Dates are supplied by the application; no holiday service is contacted. This wrapper does not replay missed executions.

Run `pytest tests/test_scheduler_calendar_exclusions.py`.
