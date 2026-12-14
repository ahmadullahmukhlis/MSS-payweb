# Add authorized correlated request and diagnostic timelines

TraceReader returns oldest-first, keyset-paginated watcher events for a correlation ID. An explicit application authorization callback is mandatory and must enforce operator and tenant access; correlation IDs are not credentials. Uses existing watcher schema and metadata-only records. It does not expose bodies or SQL arguments.
