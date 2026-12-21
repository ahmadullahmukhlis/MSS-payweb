# Add http server timing contract

API: `pyweb.http_response_timing`.

- `timing_metric(name,duration_ms,*,description=None)`
- `timing_header(metrics)`
- `append_timing(response,name,duration_ms,**options)`
- `elapsed_ms(start,end)`
- `timed_call(callback,*args,clock=perf_counter,**kwargs)`
- `timing_summary(metrics)`
- `timing_budget(metrics,*,maximum_ms)`
- `timing_context(name,collector,*,clock=perf_counter)`
- `install_response_timing(app)`
- `timed_response(response,metrics)`

Usage examples in regression tests. CI not verified.
