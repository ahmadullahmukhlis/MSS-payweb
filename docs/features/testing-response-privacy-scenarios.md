# Add testing response privacy scenarios

Module: `pyweb.testing_response_privacy_inventory`.

- `privacy_markers(markers)`
- `privacy_response_sizes(responses,*,maximum=100)`
- `privacy_status_histogram(responses,*,maximum=100)`
- `privacy_require_no_store(responses,*,maximum=100)`
- `privacy_assert_sensitive_batch(responses,markers,*,maximum=100,encoded=True)`
- `privacy_assert_headers_absent(responses,names,*,maximum=100)`
- `privacy_report_batch(responses,markers,*,maximum=100,encoded=True)`
- `privacy_assert_no_redirect_secrets(responses,markers,*,maximum=100)`
- `privacy_assert_response_budget(responses,*,max_total,maximum=100)`
- `privacy_test_callback(markers,*,encoded=True)`

Regression tests provide usage examples. CI execution pending.
