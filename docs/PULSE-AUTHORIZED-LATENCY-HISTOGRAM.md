# Add policy-scoped route latency histograms and slow-request rates

Generate histograms for one authorized route and a bounded time window. Each bucket is non-overlapping; the final bucket has no upper bound. Only completed, nonnegative duration samples are counted. Do not treat sampled diagnostics as exact total traffic.
