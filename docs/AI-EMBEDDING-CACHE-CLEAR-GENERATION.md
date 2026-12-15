# Prevent in-flight embedding responses from repopulating cleared cache

Cache invalidation now advances an internal generation. A response from a request started before clear is returned to its original caller but cannot repopulate the cleared cache. This is process-local invalidation, not provider cancellation.
