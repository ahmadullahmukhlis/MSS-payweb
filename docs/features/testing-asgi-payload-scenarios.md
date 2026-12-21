# Add testing asgi payload scenarios

Module: `pyweb.testing_asgi_request_concurrency`.

- `scenario_document(row)`
- `scenario_inventory(rows)`
- `scenario_expected(rows)`
- `scenario_assert(responses,rows)`
- `async execute_payload_scenarios(app,rows,*,limit=8,timeout=30)`
- `async execute_payload_checked(app,rows,**options)`
- `async execute_payload_waves(app,waves,**options)`
- `scenario_assert_json(responses,expected)`
- `async execute_payload_report(app,rows,**options)`
- `scenario_assert_distinct_header(responses,name)`

Regression tests provide usage examples. CI execution pending.
