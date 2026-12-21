# Add testing lifespan state propagation

Module: `pyweb.testing_application_lifespan_contract`.

- `lifespan_state_app(app,state)`
- `lifespan_state_subset(state,keys)`
- `lifespan_state_changes(before,after)`
- `lifespan_state_require_absent(state,keys)`
- `lifespan_state_client(app,*,expected_state=None)`
- `async lifespan_state_request(app,path,*,expected_state=None)`
- `async lifespan_state_callback(app,callback,*,expected_state=None)`
- `async lifespan_state_assert_response(app,path,expected,*,expected_state=None)`
- `async lifespan_state_cycle_requests(app,path,*,cycles=2)`
- `async lifespan_state_isolation(app,path,*,cycles=2)`

Regression tests provide usage examples. CI execution pending.
