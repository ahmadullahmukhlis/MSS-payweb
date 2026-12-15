# Support absolute UTC queue scheduling

Queue.dispatch_at accepts a timezone-aware datetime, rounds upward to whole seconds, dispatches overdue jobs immediately, and uses existing maximum delay and transaction behavior.
