# Add request correlation integration

Module: `pyweb.http_request_id_policy`.

- `request_id_header(values,*,trust=False)`
- `request_id_from_scope(scope,*,trust=False)`
- `current_request_id(request)`
- `request_id_response(response,identifier)`
- `request_id_headers(identifier,headers=None)`
- `request_id_log_context(request,fields=None)`
- `request_id_message(message,identifier)`
- `request_id_scope(scope,identifier)`
- `correlation_middleware(app,*,trust_inbound=False)`
- `install_request_correlation(app,*,trust_inbound=False)`

Regression tests provide usage examples. CI execution pending. Inbound correlation IDs should only be trusted behind a trusted proxy.
