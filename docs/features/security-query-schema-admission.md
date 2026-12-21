# Add security query schema admission

Module: `pyweb.security_request_query_budget`.

- `query_key_policy(allowed,*,required=(),repeatable=())`
- `query_schema_parse(query,allowed,*,required=(),repeatable=(),**limits)`
- `query_schema_values(query,allowed,*,required=(),repeatable=(),**limits)`
- `query_schema_status(query,allowed,**options)`
- `query_schema_report(query,allowed,**options)`
- `query_schema_dependency(allowed,**options)`
- `query_schema_middleware(app,allowed,**options)`
- `query_schema_transform(query,allowed,transforms,**options)`
- `query_schema_restrict(allowed,requested,*,required=())`
- `query_schema_factory(allowed,**options)`

Regression tests provide usage examples. CI execution pending.
