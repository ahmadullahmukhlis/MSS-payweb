# Add security header schema admission

Module: `pyweb.security_request_header_count_limit`.

- `header_syntax(name,value)`
- `header_schema_names(names)`
- `header_schema_parse(headers,*,required=(),singleton=(),**limits)`
- `header_schema_values(headers,**options)`
- `header_schema_status(headers,**options)`
- `header_schema_dependency(**options)`
- `header_schema_middleware(app,**options)`
- `header_schema_public_report(headers,**options)`
- `header_schema_project(headers,names,**options)`
- `header_schema_factory(**options)`

Regression tests provide usage examples. CI execution pending.
