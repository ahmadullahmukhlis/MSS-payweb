# Scheduler dashboard

Use `pyweb schedule:cron-list --table` to inspect registered task names, cron expressions, timezones and overlap lock durations. `pyweb schedule:cron-run --table` executes due tasks and displays completed, failed and skipped results. Existing default JSON output and nonzero exit status on failure are preserved. Listing does not execute tasks. Tests: `python -m pytest tests/test_cli_scheduler_dashboard.py -q`.
