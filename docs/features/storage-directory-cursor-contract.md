# Add storage directory cursor contract

Module: `pyweb.storage_directory_manifest_pagination`.

- `inventory_cursor_names(names,*,after=None,limit=100)`
- `inventory_cursor_pages(names,*,limit=100)`
- `inventory_page_checked(storage,directory=None,*,after=None,limit=100,maximum=10000)`
- `inventory_page_authorized(storage,directory=None,*,actor,authorize,after=None,limit=100,maximum=10000)`
- `inventory_page_sizes(page)`
- `inventory_name_changes(before,after)`
- `inventory_size_filter(storage,directory=None,*,minimum=0,maximum_size=2**63-1,maximum=10000)`
- `inventory_group_extensions(storage,directory=None,*,maximum=10000)`
- `inventory_page_json(storage,directory=None,**options)`
- `inventory_page_response(storage,directory=None,**options)`

Regression tests provide usage examples. Quota enforcement requires a lock shared by all writers. CI execution pending.
