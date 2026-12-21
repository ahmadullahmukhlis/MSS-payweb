# Add telemetry sampling policy

API module: `pyweb.telemetry_request_sampling`.

- `validate_sample_rate(rate)`
- `sample_identifier(identifier,rate)`
- `sampling_paths(paths,*,maximum=1000)`
- `sampling_decision(path,identifier,*,rate=.1,always_paths=())`
- `is_sampled()`
- `sampling_context(enabled)`
- `sampling_callback(callback)`
- `sample_count(identifiers,rate,*,maximum=10000)`
- `sample_report(identifiers,rate,*,maximum=10000)`
- `configured_sampling(app,*,rate=.1,always_paths=())`

See regression tests for usage. CI execution pending.
