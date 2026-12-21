# Add http cache variant contract

Module: `pyweb.http_response_vary_policy`.

- `variant_key(response,request_headers,*,namespace='default')`
- `vary_inventory(values)`
- `vary_union(*values)`
- `vary_is_reusable(response)`
- `vary_require(response,*fields)`
- `vary_report(response,request_headers)`
- `vary_variant_index(response,requests,*,namespace='default')`
- `vary_select(response,requests,target)`
- `vary_private(response)`
- `vary_negotiated(response,*,language=False,encoding=False)`

Regression tests provide usage examples. CI execution pending. Inbound correlation IDs should only be trusted behind a trusted proxy.
