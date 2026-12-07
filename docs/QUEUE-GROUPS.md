# Queue batches and chains

Upgrade existing applications by copying docs/upgrade/0006_queue_groups.py into database/migrations and running pyweb migrate with workers stopped. Start only updated workers after the migration.

```python
group = queue.batch([('send_email', {'id': 1}), ('send_email', {'id': 2})])
chain = queue.chain([('prepare', {'id': 1}), ('finish', {'id': 1})])
print(queue.group_status(group))
```

All group jobs are inserted transactionally, up to 1000 jobs, with optional caller session. Batch members are independently runnable. Chain successors remain waiting until their predecessor commits a successful, still-owned attempt. A failed predecessor blocks later jobs until explicitly retried successfully. Status includes counts, completion and failures; unknown groups return None. Workers remain at-least-once and handlers must be idempotent. Group IDs are not authorization tokens. No HTTP or tenant-facing status route is exposed. Job records must be retained while groups are tracked. Completion callbacks are documented below; cross-database concurrent verification remains an acceptance gate. Downgrade is refused while waiting jobs exist; stop all workers before schema changes.

## Cancel a group

Call queue.cancel_group(group_id) or run pyweb queue:cancel-group GROUP_ID. Pending, waiting, failed and running jobs become cancelled and their leases are invalidated. Completed jobs stay done. Running Python handlers are not forcibly interrupted: check JobContext.heartbeat() during long operations and stop safely if it returns false. External side effects already performed cannot be rolled back by cancellation. Cancelled jobs cannot be retried through queue.retry. A worker that claimed a job just before cancellation may still enter its handler. Use idempotency and external fencing for sensitive operations. The group status includes cancelled (count) and finished (no pending, waiting or running jobs); complete still means every job succeeded. A failed job may still be retried until the group is cancelled. Use pyweb queue:group GROUP_ID to inspect status. These commands are trusted operator CLI commands, not public API endpoints. Deploy updated workers together and do not mix old and new workers. Cross-database concurrent cancellation stress testing remains outstanding.

## Durable completion callbacks

Register trusted callback job handlers on every worker, just like ordinary jobs.

```python
queue.register('notify', notify_handler)
group = queue.batch([('prepare', {'id': 7})],
    on_success='notify', on_failure='notify', on_finally='notify')
print(queue.group_callbacks(group))
```

The same options are available for chain(). Each callback receives a JSON object containing group_id and event. Success means all member jobs succeeded, including after explicit retry. Failure means a member exhausted its attempts; transient failures do not trigger it. Finally means the first settled outcome (all members terminal, or a chain blocked by a failed predecessor). It can be queued before a later manual retry succeeds. Cancellation skips inapplicable success/failure notifications and settles the finally notification. Already queued callbacks remain valid historical notifications. Callbacks are independent jobs; no ordering guarantee is made when multiple workers are active or member jobs are retried. Read current group status if needed; callback payloads are event identifiers, not immutable snapshots of member counts.

Callback records are inserted in the same transaction as the group and use reserved negative chain steps and waiting/skipped states in the existing jobs table; no new migration is needed after 0006. Stop all old workers before deploying because older group readers and cancellation paths do not understand callback records. Workers reconcile actionable groups before claiming jobs and after an idle attempt-limit sweep. Group rows are write-locked and current state rechecked before promotion; retry and cancellation settle relevant events while holding that lock. A worker crash after member completion does not lose the callback record. Each configured event is promoted at most once, but execution remains at-least-once, and callbacks must be idempotent (use group_id and event as an idempotency key). Do not delete group member or callback records until all events are settled and retention policy allows it. Callback failures can be retried independently with queue:retry JOB_ID. Group counts exclude callback rows; queue-wide stats include them. Inspect callbacks using pyweb queue:callbacks GROUP_ID.

Tests cover success, terminal/transient failure, retry, cancellation, abandoned final attempts, transaction rollback and concurrent promotion on SQLite. The external database workflow now also exercises concurrent promotion on PostgreSQL and MySQL. Full deadlock/failover/load verification remains separate; supervise workers and retry transient database failures. No new dashboard UI or exactly-once execution claim.
