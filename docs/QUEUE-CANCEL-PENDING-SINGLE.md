# Add atomic cancellation for standalone pending queue jobs

Queue.cancel(id) atomically cancels only pending standalone jobs. Running jobs and grouped jobs must use their existing management paths.
