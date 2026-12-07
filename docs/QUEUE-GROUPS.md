# Queue batches and chains

Upgrade existing applications by copying docs/upgrade/0006_queue_groups.py into database/migrations and running pyweb migrate with workers stopped. Start only updated workers after the migration.

```python
group = queue.batch([('send_email', {'id': 1}), ('send_email', {'id': 2})])
chain = queue.chain([('prepare', {'id': 1}), ('finish', {'id': 1})])
print(queue.group_status(group))
```

All group jobs are inserted transactionally, up to 1000 jobs, with optional caller session. Batch members are independently runnable. Chain successors remain waiting until their predecessor commits a successful, still-owned attempt. A failed predecessor blocks later jobs until explicitly retried successfully. Status includes counts, completion and failures; unknown groups return None. Workers remain at-least-once and handlers must be idempotent. Group IDs are not authorization tokens. No HTTP or tenant-facing status route is exposed. Job records must be retained while groups are tracked. Completion callbacks and cross-database concurrent verification remain future work. Downgrade is refused while waiting jobs exist; stop all workers before schema changes.

## Cancel a group

Call queue.cancel_group(group_id) or run pyweb queue:cancel-group GROUP_ID. Pending, waiting, failed and running jobs become cancelled and their leases are invalidated. Completed jobs stay done. Running Python handlers are not forcibly interrupted: check JobContext.heartbeat() during long operations and stop safely if it returns false. External side effects already performed cannot be rolled back by cancellation. Cancelled jobs cannot be retried through queue.retry. A worker that claimed a job just before cancellation may still enter its handler. Use idempotency and external fencing for sensitive operations. The group status includes cancelled (count) and finished (no pending, waiting or running jobs); complete still means every job succeeded. A failed job may still be retried until the group is cancelled. Use pyweb queue:group GROUP_ID to inspect status. These commands are trusted operator CLI commands, not public API endpoints. Deploy updated workers together and do not mix old and new workers. Cross-database concurrent cancellation stress testing and durable callbacks remain outstanding.
