# Implement validated all-or-nothing in-memory vector batch insertion

VectorIndex.put_many normalizes all vectors before mutating the index and rejects duplicate keys within a batch. This is local validation atomicity, not thread synchronization.
