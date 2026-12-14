# Expose scoped Nova resource counts and record action availability

Mount metadata_router with the same RecordActions registry and authentication used for administrative routes. Counts respect existing list permissions and row scope. Action availability is advisory and must never substitute for execution-time authorization.
