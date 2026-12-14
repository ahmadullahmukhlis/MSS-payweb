# Add allowlisted nested MongoDB document equality filters

Use query_nested(store, {'info.kind': 'x'}, allowed={'info.kind': str}) with a server-configured nested path catalog and tenant. Only scalar equality filters are supported. MongoDB dot-path array matching semantics apply; this is not a generic raw query language. Index approved nested paths for production and verify real MongoDB behavior.
