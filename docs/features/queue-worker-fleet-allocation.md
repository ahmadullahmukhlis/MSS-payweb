# Add queue worker fleet allocation

Module: `pyweb.queue_worker_capacity_policy`.

- `worker_fleet(capacities,running)`
- `fleet_capacity(capacities,running)`
- `fleet_allocate(capacities,running,pending)`
- `fleet_report(capacities,running,pending)`
- `fleet_utilization(capacities,running)`
- `fleet_saturated(capacities,running)`
- `fleet_overcommit(capacities,running)`
- `fleet_reserve(capacities,reservations)`
- `fleet_scale_requirement(capacities,running,pending,*,slots_per_worker)`
- `fleet_require_capacity(capacities,running,pending)`

Regression tests provide usage examples. CI execution pending.
