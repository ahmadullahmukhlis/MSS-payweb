# Add queue latency slo

API: `pyweb.queue_latency_summary`.

- `latency_values(samples,*,limit=100000)`
- `latency_median(samples,**limits)`
- `latency_variance(samples,**limits)`
- `latency_budget(samples,threshold,**limits)`
- `latency_histogram(samples,boundaries,**limits)`
- `latency_slo(samples,*,threshold,target=.95,min_samples=1,**limits)`
- `latency_trimmed_mean(samples,*,trim=.1,**limits)`
- `latency_delta(previous,current,**limits)`
- `latency_group_reports(groups,*,threshold,limit=100000)`
- `require_latency_slo(samples,**options)`

Usage examples in regression tests. CI not verified.
