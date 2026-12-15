# Add nonmutating embedding cache presence checks

EmbeddingCache.contains checks whether a cached vector is still valid without calling the provider, changing hit/miss counters, or refreshing LRU order.
