# Add container fastapi service integration

Module: `pyweb.container_service_dependency`.

- `request_container(request)`
- `service_keys(keys)`
- `resolve_services(keys)`
- `resolve_service_aliases(aliases)`
- `resolve_typed_service(key,expected_type)`
- `resolve_service_factory(key,transform)`
- `resolve_optional_services(defaults)`
- `resolve_scoped_service(key)`
- `service_binding_report(request,keys)`
- `install_application_container(app,container)`

Regression tests provide usage examples. CI execution pending.
