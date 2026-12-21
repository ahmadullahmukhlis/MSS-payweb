# Add orm checkpoint runner workflows

Module: `pyweb.orm_keyset_checkpoint_runner`.

- `checkpoint_bounds(size,max_pages)`
- `checkpoint_capacity(size,max_pages)`
- `checkpoint_result_document(result)`
- `checkpoint_result_merge(previous,current)`
- `checkpoint_result_budget(result,*,size,max_pages)`
- `checkpoint_run_checked(model,session,handler,checkpoint,**options)`
- `checkpoint_resume(model,session,handler,load,save,**options)`
- `checkpoint_after_result(result,model,session,handler,save,**options)`
- `checkpoint_handler_map(callback,consume)`
- `checkpoint_require_progress(result)`

Regression tests provide usage examples. CI execution pending.
