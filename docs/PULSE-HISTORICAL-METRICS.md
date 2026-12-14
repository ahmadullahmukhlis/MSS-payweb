# Add historical Pulse-style request analytics from stored diagnostics

Pulse(db).requests returns an aggregate time window over existing request diagnostics, with total traffic, server errors, average/max duration, query count and top route/method groups. No additional tables or raw payloads are needed. Results reflect sampled retained diagnostic records, not necessarily all requests. Expose the result only to authorized operators. Dedicated dashboard, percentile histograms and additional metrics sources remain open.
