# Add authorized request metadata lookup by diagnostic correlation ID

Use request_detail(db, operator, correlation_id, authorize) to correlate a sampled request with its watcher events. The authorization policy must permit the exact trace and request metadata. Background captures can have events without a request. Pagination and independent retention can yield partial timelines. The two reads are not a single database snapshot.
