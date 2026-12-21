# Add testing cache trace contract

Module: `pyweb.testing_cache_operation_sequence`.

- `cache_trace_rows(cache,*,maximum=1000)`
- `cache_trace_counts(cache)`
- `assert_cache_read_before_write(cache,key)`
- `assert_cache_no_writes(cache)`
- `assert_cache_keys(cache,operation,expected)`
- `assert_cache_max_operations(cache,maximum)`
- `cache_trace_since(cache,checkpoint)`
- `assert_cache_trace_since(cache,checkpoint,expected)`
- `cache_trace_report(cache)`
- `assert_cache_untouched(cache,keys)`

Regression tests provide usage examples. CI execution pending.
