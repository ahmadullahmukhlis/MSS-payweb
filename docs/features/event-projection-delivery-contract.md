# Add event projection delivery contract

Module: `pyweb.event_payload_projection`.

- `projection_schema(fields,*,required=())`
- `project_schema(payload,schema)`
- `projection_intersection(left,right)`
- `projection_union(left,right)`
- `projection_required_nonnull(payload,schema)`
- `projection_public_payload(payload,schema,*,denied)`
- `projection_pipeline(payload,*schemas)`
- `project_event_handler(handler,schema,*,denied=())`
- `project_event_routes(payload,schemas)`
- `project_event_dispatch(payload,schemas,handlers,*,authorize)`

Regression tests provide usage examples. CI execution pending.
