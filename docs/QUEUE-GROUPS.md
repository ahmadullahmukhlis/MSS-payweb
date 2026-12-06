# Queue batches and chains

Upgrade existing applications by copying docs/upgrade/0006_queue_groups.py into database/migrations and running pyweb migrate with workers stopped. Start only updated workers after the migration.

```python
group = queue.batch([('send_email', {'id': 1}), ('send_email', {'id': 2})])
chain = queue.chain([('prepare', {'id': 1}), ('finish', {'id': 1})])
print(queue.group_status(group))
```

All group jobs are inserted transactionally, up to 1000 jobs, with optional caller session. Batch members are independently runnable. Chain successors remain waiting until their predecessor commits a successful, still-owned attempt. A failed predecessor blocks later jobs until explicitly retried successfully. Status includes counts, completion and failures; unknown groups return None. Workers remain at-least-once and handlers must be idempotent. Group IDs are not authorization tokens. No HTTP or tenant-facing status route is exposed. Job records must be retained while groups are tracked. Cancellation, callbacks and cross-database concurrent verification remain future work. Downgrade is refused while waiting jobs exist; stop all workers before schema changes.
