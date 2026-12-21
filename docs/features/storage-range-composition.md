# Add storage range composition

Module: `pyweb.storage_bounded_range_reader`.

- `merge_ranges(ranges,*,max_bytes=1048576)`
- `range_intersection(left,right)`
- `range_complement(size,ranges,*,max_bytes=1048576)`
- `range_coverage(size,ranges,*,max_bytes=1048576)`
- `range_content_header(size,start,end)`
- `range_read_response(storage,name,start,end,*,actor,authorize,media_type='application/octet-stream',max_bytes=1048576)`
- `range_read_joined(storage,name,ranges,*,max_bytes=1048576)`
- `range_verify_digest(storage,name,start,end,expected,*,max_bytes=1048576)`
- `range_read_verified(storage,name,start,end,expected,*,max_bytes=1048576)`
- `range_batch_report(size,ranges,*,max_bytes=1048576)`

Conditional updates require a shared lock honored by all writers. Regression tests provide usage examples. CI execution pending.
