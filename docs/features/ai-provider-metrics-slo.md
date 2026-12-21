# Add ai provider metrics slo

Module: `pyweb.ai_provider_request_observability`.

- `observation_inventory(rows,*,maximum=100000)`
- `observation_outcomes(rows)`
- `observation_latency_budget(rows,maximum_seconds)`
- `observation_slo(rows,*,maximum_seconds,target=.95,minimum=1)`
- `observation_slo_operations(rows,**options)`
- `observation_slo_gate(metrics,**options)`
- `observation_merge(*snapshots)`
- `observation_histogram(rows,boundaries)`
- `observation_average(rows)`
- `observation_public_report(rows)`

Regression tests provide usage examples. CI execution pending.
