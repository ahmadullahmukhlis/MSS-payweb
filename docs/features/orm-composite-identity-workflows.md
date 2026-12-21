# Add orm composite identity workflows

Module: `pyweb.orm_composite_identity`.

- `identity_from_key(identity,key)`
- `identity_matches(identity,left,right)`
- `identity_index(identity,rows,*,maximum=1000)`
- `identity_difference(identity,before,after)`
- `identity_expression(identity,columns,attributes)`
- `identity_filter_query(identity,statement,columns,attributes)`
- `identity_filter_batch(identity,statement,columns,rows,*,maximum=100)`
- `identity_for_model(model)`
- `identity_model_key(model)`
- `identity_find(session,model,attributes)`

Regression tests provide usage examples. CI execution pending.
