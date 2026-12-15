# Add atomic metrics snapshot and reset for interval exports

Metrics.drain atomically captures and clears the current process-local aggregate. Exporters can use this for disjoint reporting intervals; it is not a durable delivery mechanism.
