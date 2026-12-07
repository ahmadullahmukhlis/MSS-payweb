# Calendar scheduling

Use the optional CronScheduler in app/schedule.py. New projects register it alongside the original interval scheduler. Existing applications can add cron_scheduler = CronScheduler(Database(Settings.load().database_url)) after importing the corresponding classes. Apply migrations first; the existing shared lease table is reused.

    cron_scheduler.daily_at('reconcile', '09:00', reconcile,
        timezone_name='Asia/Kabul', without_overlapping=1800)
    cron_scheduler.cron('cleanup', '0 */6 * * *', cleanup)
    cron_scheduler.hourly('refresh', refresh, minute=15)

Commands: pyweb schedule:cron-list, pyweb schedule:cron-run (one tick, exit 1 when a task fails), pyweb schedule:cron-work (continuous worker). Keep the old schedule:run/work commands for interval schedules. The numeric five-field parser accepts lists, ranges and steps on ranges or wildcard fields, with Sunday 0 or 7. Day-of-month and day-of-week are ORed when neither is a literal wildcard. Named months/weekdays, aliases, seconds and special calendar syntax are not supported. Calendar times use IANA zoneinfo; nonexistent spring-forward times are skipped, and repeated fall-back times can run twice in different UTC slots.

All workers sharing the lease database and namespace acquire one claim per UTC minute. A task can also acquire an overlap lease of explicit duration. Skipped/failed/missed slots are not replayed, and a claim is retained for two days. Synchronize worker clocks, prune expired leases, keep overlap duration longer than the job or use idempotent work with database fencing. These are leases, not exactly-once execution. Long synchronous callbacks block this scheduler; dispatch durable queue jobs for lengthy work. Conditions and callbacks are trusted server code. Failures report a generic status without leaking exceptions; application callbacks should use their own safe logging. Full Laravel scheduling syntax, subprocess execution, background execution and lifecycle hooks remain future work.

Reference: https://laravel.com/docs/13.x/scheduling .
