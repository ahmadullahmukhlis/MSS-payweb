# Support reproducible historical queue telemetry windows

Queue history accepts an optional inclusive end minute (Unix epoch minute), allowing repeatable past windows rather than only a rolling current window. Future timestamps are rejected.
