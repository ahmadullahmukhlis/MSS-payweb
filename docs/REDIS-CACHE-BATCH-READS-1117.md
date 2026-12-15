# Implement bounded Redis cache multi-key reads

RedisCache.get_many reads up to 500 distinct keys with one MGET, maintaining prefix isolation and distinguishing missing values from stored JSON null.
