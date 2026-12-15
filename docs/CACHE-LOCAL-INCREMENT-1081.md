# Implement atomic integer cache counters with preserved expiry

Cache.increment atomically changes an integer counter, initializing absent or expired entries with the supplied TTL and preserving existing expiry. Negative increments are supported.
