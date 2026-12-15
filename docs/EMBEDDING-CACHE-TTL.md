# Add optional monotonic expiration to local embedding cache

Optional ttl_seconds expires entries using monotonic time, retains the existing default non-expiring behavior, and clears expiration metadata on eviction and cache clearing.
