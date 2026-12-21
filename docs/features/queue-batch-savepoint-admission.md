# Add queue batch savepoint admission

Module: `pyweb.queue_transactional_dispatch_batch`.

- `batch_handler_policy(queue,allowed)`
- `prepare_allowed_batch(queue,items,*,allowed,**limits)`
- `batch_delay_bounds(queue,items,**limits)`
- `batch_payload_budget_remaining(queue,items,*,max_total_bytes=1048576,**limits)`
- `batch_require_nonempty(queue,items,**limits)`
- `batch_plan_fingerprint(queue,items,**limits)`
- `dispatch_batch_savepoint(queue,items,*,session,**limits)`
- `dispatch_allowed_savepoint(queue,items,*,session,allowed,**limits)`
- `dispatch_authorized_savepoint(queue,items,*,session,actor,authorize,**limits)`
- `dispatch_fingerprint_savepoint(queue,items,*,session,expected,**limits)`

Savepoint rollback depends on dispatch using the supplied database session; external side effects are not rolled back.
CI execution pending.
