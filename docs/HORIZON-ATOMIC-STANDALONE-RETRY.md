# Add atomic authorized retry of selected standalone failed jobs

Retry only standalone failed jobs with registered handlers. All selected IDs must pass policy and remain failed; the operation rolls back on a competing state change. Grouped jobs are deliberately excluded because their callback and dependency lifecycle requires the existing group-aware retry path. Jobs must remain idempotent.
