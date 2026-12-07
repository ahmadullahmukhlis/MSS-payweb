# Cooperative worker supervision

Install migration 0009 before enabling the feature. Existing projects copy docs/upgrade/0009_queue_workers.py into database/migrations, apply pyweb migrate, and construct Queue(db, supervision=True). New generated projects use PYWEB_QUEUE_SUPERVISION=true. Restart updated API and worker processes after migration. The option is disabled by default. For metadata.create_all test setups, import pyweb.queue_supervision before creating tables.

Each supervised queue:work run registers a fresh random worker identifier in the shared SQL database, using the same identifier for optional attempt history. Use one Queue instance per worker process; do not run overlapping supervised contexts on one instance. Worker status is idle, busy (polling or executing), paused, stopped or stale. The default heartbeat timeout is 30 seconds. The worker writes a heartbeat at poll boundaries, after processing, while paused and when a context-aware job successfully calls JobContext.heartbeat(). Idle and paused workers poll every second. A long handler without cooperative heartbeats can be reported stale even while running. Stale is an observation, not proof of a dead process or permission to run the same job. Job leases and their expiry are independent. Synchronize clocks, use idempotent handlers and call heartbeat periodically during long operations. A graceful Python context exit records stopped; process kills may leave stale rows. Missing/pruned registrations stop the worker loop with an error. External process managers remain responsible for restart, SIGTERM handling, and graceful shutdown policies.

The existing operator dashboard offers an explicit Refresh workers button, recent 100 registrations, desired pause flags, last heartbeat timestamps, and confirmed Pause/Resume actions. All worker data and mutations require an authorized operator bearer token. Pause takes effect at the next polling boundary: an already accepted polling iteration may claim and execute one job. It does not interrupt a handler, revoke job leases or pause other workers. Resume clears the flag. A fresh worker process has a fresh registration and is not paused by a previous worker's flag. Commands affect only registered workers, not standalone queue:once or unsupervised workers. The dashboard requires supervision enabled on the API instance.

Commands:
    pyweb queue:workers
    pyweb queue:pause WORKER_ID
    pyweb queue:resume WORKER_ID
    pyweb queue:workers-prune --days 7

Pruning deletes registrations whose expiry is older than the retention cutoff, not jobs or history. Schedule explicitly, use a retention period much longer than expected job runtimes, and never treat a stale status as a safe termination signal. Database errors may interrupt the worker; use a process manager and keep queue delivery at-least-once. No operating-system process spawning, automatic balancing, global queue pause or Redis supervisor orchestration is introduced here.

Five focused SQLite/HTTP tests and fifteen existing queue callback/history/dashboard tests passed on mirrored source. External database and browser tests now cover worker control; actual CI execution remains outstanding.
