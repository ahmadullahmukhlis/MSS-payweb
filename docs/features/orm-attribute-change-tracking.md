# Add orm attribute change tracking

Module: `pyweb.orm_attribute_changes`.

- `original_attributes(changes)`
- `attribute_original(changes,key,default=None)`
- `attribute_delta(changes,current)`
- `attribute_changed_keys(changes,current)`
- `attribute_is_dirty(changes,current,*keys)`
- `restore_attributes(changes,current,keys=None)`
- `sync_attribute_subset(changes,current,keys)`
- `attribute_change_report(changes,current)`
- `attribute_change_guard(changes,current,allowed)`
- `attribute_tracker_for_model(model,fields)`

Regression tests provide usage examples. CI execution pending.
