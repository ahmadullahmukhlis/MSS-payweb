# Add security audit record projection

API module: `pyweb.security_audit_context_projection`.

- `audit_fields(fields)`
- `audit_required(context,allowed,required,**limits)`
- `audit_json(context,allowed,**limits)`
- `audit_record(action,context,allowed,*,clock,maximum_bytes=4096)`
- `audit_records(records,allowed,*,maximum=100,maximum_bytes=4096)`
- `audit_projector(allowed,*,maximum_bytes=4096)`
- `audit_context_merge(left,right,allowed,**limits)`
- `audit_renamed(context,aliases,**limits)`
- `audit_context_size(context,allowed,**limits)`
- `emit_audit(sink,action,context,allowed,*,clock,maximum_bytes=4096)`

See regression tests for usage. CI execution pending.
