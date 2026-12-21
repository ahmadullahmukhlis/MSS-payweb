# Add mail template schema rendering

Module: `pyweb.mail_template_context`.

- `context_schema(*,required=(),optional=(),defaults=None)`
- `context_apply_schema(values,schema)`
- `context_schema_errors(values,schema)`
- `context_checked(values,schema,validators)`
- `context_template_fields(template)`
- `context_render_text(template,values,*,max_bytes=65536)`
- `context_render_html(template,values,*,max_bytes=65536)`
- `context_render_subject(template,values)`
- `context_render_message(subject,body,values,*,html=False,max_bytes=65536)`
- `context_renderer(schema,*,subject,body,html=False,max_bytes=65536)`

Template rendering, where applicable, assumes trusted templates and HTML text or quoted ordinary attribute contexts; it does not validate URLs or JavaScript contexts. Regression tests provide usage examples. CI execution pending.
