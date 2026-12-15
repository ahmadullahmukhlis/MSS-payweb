# Implement bounded batch RAG reference indexing

RAG.add_many validates up to 100 unique references before requesting embeddings, and publishes using the index batch API only after all embeddings succeed. Provider requests may incur costs even if a later embedding fails.
