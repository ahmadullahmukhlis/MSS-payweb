# Support bounded embedding cache resizing with LRU eviction

EmbeddingCache.resize changes the bounded capacity while maintaining LRU order and expiry bookkeeping. Increasing capacity does not trigger provider requests.
