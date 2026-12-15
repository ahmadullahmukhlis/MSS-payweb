# Integrate persistent vector batch insertion and similarity filtering

PersistentVectorIndex overrides batch insertion and clear to operate on SQL records within its collection, and accepts the same optional similarity threshold as the local index. Batch validation precedes SQL mutation.
