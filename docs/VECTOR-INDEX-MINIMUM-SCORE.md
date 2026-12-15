# Add optional similarity threshold to vector search

VectorIndex.search accepts a cosine similarity threshold from -1 to 1. Top-k ranking remains bounded and callers omitting the threshold retain all candidates.
