# Add mail batch delivery workflows

Module: `pyweb.mail_batch_dispatch_plan`.

- `mail_batch_items(items,*,maximum=100)`
- `mail_item_bytes(item)`
- `mail_batch_report(items,*,maximum=100)`
- `mail_batch_split(items,size,*,maximum=1000)`
- `mail_batch_from_documents(documents,*,maximum=100)`
- `mail_batch_documents(items,*,maximum=100)`
- `mail_batch_authorized(sender,items,*,actor,authorize,maximum=100,maximum_bytes=1048576)`
- `mail_batch_render(records,render,*,maximum=100)`
- `mail_batch_dispatch(sender,items,send,*,actor,authorize,**limits)`
- `mail_batch_require_unique(items,*,maximum=100)`

Regression tests provide usage examples. CI execution pending.
