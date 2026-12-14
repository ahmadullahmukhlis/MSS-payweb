# Queue worker fleet summary

WorkerRegistry.summary aggregates all persisted worker registrations in SQL rather than counting only the first listing page. Expired non-stopped workers count as stale, matching the worker listing. Active means idle, busy or paused with a nonexpired heartbeat; stopped and stale registrations are excluded. The authorized /operations/workers endpoint adds a summary field when supervision is enabled. This is a heartbeat snapshot, not proof of available processing capacity or job completion. The listing and summary may differ transiently during concurrent updates.
