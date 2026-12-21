# Add queue weighted fair dispatch

API: `pyweb.queue_fair_dispatch_plan`.

- `validate_backlogs(backlogs)`
- `weighted_dispatch(backlogs,weights,*,limit)`
- `dispatch_counts(plan)`
- `remaining_backlogs(backlogs,plan)`
- `capacity_dispatch(backlogs,*,slots,running=0)`
- `dispatch_batches(backlogs,*,batch_size,limit)`
- `dispatch_report(backlogs,plan)`
- `restricted_dispatch(backlogs,allowed,*,limit)`
- `dispatch_with_reservations(backlogs,reservations,*,limit)`
- `dispatch_coverage(backlogs,plan)`

Usage examples in regression tests. CI not verified.
