# Add orm sort query policy

Module: `pyweb.orm_query_sort_application`.

- `sort_inventory(columns,fields)`
- `parse_sort(columns,value)`
- `sort_document(columns,rows)`
- `sort_request(statement,columns,value,**options)`
- `sort_allowed(columns,fields,allowed)`
- `sort_with_default(columns,fields,default)`
- `reverse_sort(columns,fields)`
- `stable_sort_fields(columns,fields,tie_breaker)`
- `sort_to_parameter(columns,fields)`
- `sort_policy_query(statement,columns,value,*,allowed,default=(),tie_breaker=None,nulls=None)`

Regression tests provide usage examples. CI execution pending.
