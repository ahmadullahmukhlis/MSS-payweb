# Expose persistent vector collection counts and existence checks

PersistentVectorIndex.count and contains query SQL records within the configured collection rather than the inherited in-memory dictionary. Neither loads vector contents.
