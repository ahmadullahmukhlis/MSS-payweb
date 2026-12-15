# Enforce numeric vector types and bounded dimensions

VectorIndex rejects ambiguous booleans, nonnumeric values, overflowing integers and invalid dimension or search limits before computing cosine similarity. The index remains process-local.
