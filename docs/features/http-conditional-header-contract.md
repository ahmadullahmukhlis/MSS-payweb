# Add http conditional header contract

Module: `pyweb.http_conditional_write_policy`.

- `parse_bounded_etags(header,*,max_tags=128)`
- `strong_tag_candidates(header,**limits)`
- `weak_tag_candidates(header,**limits)`
- `conditional_create_status(header,current)`
- `require_conditional_create(header,current)`
- `conditional_update_status(header,current,*,allow_wildcard=False)`
- `require_conditional_update(header,current,**options)`
- `conditional_delete_status(header,current,**options)`
- `etag_response_headers(data)`
- `conditional_operation_report(operation,header,current)`

These are precondition checks, not database-level compare-and-swap operations.
Regression tests provide usage examples. CI execution pending.
