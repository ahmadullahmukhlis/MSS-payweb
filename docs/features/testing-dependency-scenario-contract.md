# Add testing dependency scenario contract

API module: `pyweb.testing_fastapi_dependency_override_context`.

- `override_values(app,values)`
- `override_sequence(app,dependency,values)`
- `override_recording(app,dependency,callback)`
- `override_async_value(app,dependency,value)`
- `assert_override_count(app,count)`
- `assert_override_value(app,dependency,expected)`
- `override_unavailable(app,dependency,*,status=503)`
- `override_nested(app,*groups)`
- `override_required(app,dependency)`
- `override_transaction(app,dependency,resource_factory)`

See the accompanying regression tests for examples. CI execution required before release.
