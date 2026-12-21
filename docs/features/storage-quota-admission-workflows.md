# Add storage quota admission workflows

Module: `pyweb.storage_directory_usage_budget`.

- `quota_projection(result,*,added_bytes,added_files=1)`
- `quota_batch_projection(result,sizes)`
- `quota_batch_admission(result,sizes,*,max_bytes,max_files)`
- `quota_replacement(result,old_size,new_size)`
- `quota_release(result,size)`
- `quota_utilization(result,*,max_bytes,max_files)`
- `quota_require_batch(result,sizes,*,max_bytes,max_files)`
- `quota_fleet_report(results,limits)`
- `quota_write_new(storage,name,data,*,lock,max_bytes,max_files)`
- `quota_admission_rule(*,max_bytes,max_files)`

Regression tests provide usage examples. Quota enforcement requires a lock shared by all writers. CI execution pending.
