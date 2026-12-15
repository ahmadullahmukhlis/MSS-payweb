# Implement atomic Redis cache add and pull

RedisCache.add uses SET NX EX; pull uses atomic GETDEL (Redis 6.2 or later). The namespace prefix is preserved and JSON null remains distinct from a missing key.
