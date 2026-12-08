# Scheduler UTC execution window

Wrap existing scheduled callbacks in an explicit UTC hour window, including overnight windows. Skipped executions are not replayed. This is not a cron parser or timezone-local daylight saving policy.

Run `pytest tests/test_scheduler_clock_window_policy.py`.
