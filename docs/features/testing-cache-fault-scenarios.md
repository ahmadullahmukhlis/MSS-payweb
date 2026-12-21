# Add testing cache fault scenarios

API module: `pyweb.testing_storage_failure_adapter`.

- `failure_remaining(adapter,name)`
- `failure_calls_before_fault(adapter,name)`
- `failure_snapshot(adapter)`
- `failure_policy(adapter,*,fail_after=0,fail_count=None)`
- `failure_subset(adapter,operations)`
- `assert_failure_calls(adapter,operation,count)`
- `assert_fault_exhausted(adapter,operation)`
- `retry_storage(adapter,operation,*args,attempts=3,**kwargs)`
- `failure_plan(adapter,operation)`
- `failure_scope(storage,*,operations,fail_after=0,fail_count=None)`

See the accompanying regression tests for examples. CI execution required before release.
