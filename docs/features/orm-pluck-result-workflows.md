# Add orm pluck result workflows

Module: `pyweb.orm_query_column_pluck`.

- `pluck_first(session,statement,value_column,*,default=None)`
- `pluck_unique(session,statement,value_column,*,maximum=10000)`
- `pluck_nonnull(session,statement,value_column,*,maximum=10000)`
- `pluck_pairs(session,statement,key_column,value_column,*,maximum=10000)`
- `pluck_transform(session,statement,value_column,callback,*,maximum=10000)`
- `pluck_count_values(session,statement,value_column,*,maximum=10000)`
- `pluck_require_one(session,statement,value_column)`
- `pluck_group(session,statement,value_column,key_column,*,maximum=10000)`
- `pluck_allowed(session,statement,columns,field,*,allowed,maximum=10000)`
- `pluck_report(session,statement,value_column,*,maximum=10000)`

Regression tests provide usage examples. CI execution pending.
