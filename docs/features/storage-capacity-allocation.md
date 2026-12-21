# Add storage capacity allocation

Module: `pyweb.storage_disk_capacity_probe`.

- `capacity_basis_points(result)`
- `capacity_free_ratio(result)`
- `capacity_project(result,size,*,reserve=0)`
- `capacity_release(result,size)`
- `capacity_candidates(results,size,*,reserve=0)`
- `select_capacity_disk(results,size,*,reserve=0)`
- `capacity_allocation(results,sizes,*,reserve=0)`
- `capacity_fleet_totals(results)`
- `capacity_threshold_report(result,*,minimum_free=0,maximum_used_bps=10000)`
- `capacity_write_plan(results,objects,*,reserve=0)`

Regression tests provide usage examples. CI execution pending.
