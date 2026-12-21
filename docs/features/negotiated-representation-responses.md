# Add negotiated representation responses

Module: `pyweb.http_representation_selection`.

- `representation_inventory(available,*,maximum=64)`
- `representation_catalog(available,*,maximum=64)`
- `representation_documents(available,*,maximum=64)`
- `representation_from_documents(documents,*,maximum=64)`
- `representation_filter(available,*,media=None,language=None,maximum=64)`
- `representation_require(available,**preferences)`
- `representation_from_request(request,available,*,maximum=64)`
- `representation_response(row,body,*,status=200,maximum_bytes=1048576)`
- `representation_renderers(available,renderers)`
- `render_negotiated(request,available,renderers,data,*,maximum_bytes=1048576)`

Regression tests provide usage examples. CI execution pending. Inbound correlation IDs should only be trusted behind a trusted proxy.
