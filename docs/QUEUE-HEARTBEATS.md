# Cooperative job heartbeats

Register an opt-in two-argument handler using `queue.register('job', handler, with_context=True)`. The context exposes the job ID, attempt number and `heartbeat()`. Call heartbeat before the lease expires during long-running jobs. A false result means the attempt no longer owns a valid lease: stop work safely. Expired attempts cannot renew their lease or complete the job record. Existing one-argument handlers continue to work.

This is cooperative renewal, not a background heartbeat thread or exactly-once delivery. Jobs must be idempotent, particularly for external writes. Set leases to cover indivisible operations, synchronize worker clocks, and use external fencing/idempotency keys where required. Multi-process database tests and queue batching/chaining remain separate work.
