# Add bounded queue telemetry retention batches

prune_batch deletes at most 500 expired queue attempts and reports whether another batch is needed; existing prune is unchanged.
