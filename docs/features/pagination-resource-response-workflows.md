# Add pagination resource response workflows

Module: `pyweb.pagination_resource_contract`.

- `expected_page_rows(total,page,size,*,maximum_size=100)`
- `checked_page_items(items,*,total,page,size,maximum_size=100)`
- `page_identity_contract(items,identity,**policy)`
- `page_resource_with_identity(items,*,identity,total,page,size,url,serialize,maximum_size=100)`
- `page_resource_json(items,*,maximum_bytes=1048576,**options)`
- `page_resource_response(items,**options)`
- `page_resource_private_response(items,**options)`
- `page_resource_empty(*,url,size=20,serialize=lambda v:v)`
- `page_resource_report(items,*,total,page,size,maximum_size=100)`
- `page_resource_factory(*,size,url,serialize,maximum_size=100)`

Regression tests provide usage examples. CI execution pending.
