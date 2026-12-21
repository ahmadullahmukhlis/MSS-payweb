# Add database projection cardinality contract

API module: `pyweb.database_projection_cardinality`.

- `at_least(query,columns,count,*,maximum=1000)`
- `exactly(query,columns,count)`
- `at_most(query,columns,count)`
- `nonempty_projection(query,columns,*,maximum=1000)`
- `projection_values(query,column,*,minimum=0,maximum=1000)`
- `projection_index(query,key,columns,*,maximum=1000)`
- `projection_transform(query,columns,callback,*,minimum=0,maximum=1000)`
- `projection_require_unique(query,columns,*,key,maximum=1000)`
- `projection_require_nonnull(query,columns,*,maximum=1000)`
- `cardinality_report(query,columns,*,minimum=0,maximum=1000)`

See tests for usage. CI verification pending.
