# Normalize numeric overflow errors from embedding providers

Provider integers that cannot convert to finite floats are rejected without populating the cache.
