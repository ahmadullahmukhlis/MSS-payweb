# Expose bounded local embedding cache expiration maintenance

EmbeddingCache.prune_expired removes up to the specified number of expired entries under the cache lock without provider requests; non-expiring entries are preserved.
