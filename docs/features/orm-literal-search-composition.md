# Add orm literal search composition

Module: `pyweb.orm_query_literal_search`.

- `escape_search_term(term)`
- `search_pattern(term,*,mode='contains')`
- `search_columns(columns,fields)`
- `search_expression(columns,term,*,mode='contains',case_sensitive=False)`
- `search_fields_query(statement,columns,fields,term,**options)`
- `search_terms(value,*,maximum=10)`
- `search_all_terms(statement,columns,value,**options)`
- `search_any_terms(statement,columns,value,**options)`
- `search_exclude(statement,columns,term,**options)`
- `search_policy_query(statement,columns,fields,term,*,allowed,**options)`

Regression tests provide usage examples. CI execution pending.
