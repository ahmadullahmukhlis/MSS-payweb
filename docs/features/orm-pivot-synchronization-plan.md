# Add orm pivot synchronization plan

Module: `pyweb.orm_pivot_difference`.

- `pivot_sync_plan(current,requested)`
- `pivot_add_plan(current,requested)`
- `pivot_remove_plan(current,removed)`
- `pivot_toggle_plan(current,requested)`
- `pivot_plan_counts(plan)`
- `pivot_no_changes(current,requested)`
- `pivot_authorized_plan(current,requested,*,actor,authorize)`
- `pivot_apply_plan(plan,attach,detach)`
- `pivot_sync_transaction(db,current,requested,*,actor,authorize,attach,detach)`
- `pivot_attributes_delta(current,requested)`

Regression tests provide usage examples. CI execution pending.
