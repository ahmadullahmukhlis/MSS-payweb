# Add structured log handler integration

API module: `pyweb.log_context`.

- `validated_context(fields)`
- `merge_context(base,extra)`
- `require_context(*keys)`
- `context_with_defaults(defaults)`
- `bind_log_callback(callback,**fields)`
- `bind_async_log_callback(callback,**fields)`
- `configure_context_handler(handler,*,json_format=True)`
- `remove_context_filters(handler)`
- `log_record_context(record)`
- `context_field_count()`

See regression tests for usage. CI execution pending.
