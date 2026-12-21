# Add orm filter request contract

Module: `pyweb.orm_query_filter_operators`.

- `filter_operators()`
- `filter_inventory(columns,filters,*,maximum=50)`
- `filters_from_mapping(columns,values)`
- `filter_document(columns,rows)`
- `filter_document_query(statement,columns,rows)`
- `filter_expression(columns,field,operator,value)`
- `apply_any_filters(statement,columns,filters)`
- `apply_filter_groups(statement,columns,groups)`
- `filter_allowed_operators(columns,filters,policy)`
- `filter_query_policy(statement,columns,filters,policy)`

Regression tests provide usage examples. CI execution pending.
