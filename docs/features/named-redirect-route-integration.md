# Add named redirect route integration

Module: `pyweb.security_named_redirect_destinations`.

- `redirect_catalog(registry)`
- `redirect_allowed_fields(registry,name)`
- `redirect_parameter_schema(registry,name,params,*,required=())`
- `redirect_destination_response(registry,name,params=None,*,status=303)`
- `redirect_authorized(registry,name,params=None,*,actor,authorize,status=303)`
- `redirect_catalog_subset(registry,names,policy)`
- `redirect_registry_merge(policy,*registries)`
- `redirect_registry_changes(before,after)`
- `redirect_dependency(registry,name,*,required=())`
- `redirect_catalog_report(registry)`

Regression tests provide usage examples. CI execution pending.
