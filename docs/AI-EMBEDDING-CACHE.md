# Implement explicit bounded model-scoped embedding cache

Create separate cache instances for each trusted tenant and embedding model/version. Only successful validated embeddings are cached, with a bounded least-recently-used eviction policy and defensive copies. This is a process-local cache, not distributed or persistent storage. Hash keys do not make embeddings nonsensitive; avoid sharing cache instances across unauthorized principals.
