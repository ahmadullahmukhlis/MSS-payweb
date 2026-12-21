# Add cache json document contract

API: `pyweb.cache_json_codec`.

- `canonical_cache_bytes(value,*,maximum=65536)`
- `cache_document_digest(value,**limits)`
- `cache_document_size(value,**limits)`
- `encode_versioned_document(value,version,**limits)`
- `decode_versioned_document(data,version,*,maximum=65536)`
- `cache_document_fields(data,fields,*,maximum=65536)`
- `cache_document_merge(data,changes,*,maximum=65536)`
- `cache_document_remove(data,fields,*,maximum=65536)`
- `cache_document_matches(data,expected,*,maximum=65536)`
- `migrate_cache_document(data,*,source,target,migrate,maximum=65536)`

Usage examples in regression tests. CI not verified.
