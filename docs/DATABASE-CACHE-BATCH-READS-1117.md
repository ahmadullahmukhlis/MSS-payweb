# Implement scoped database cache multi-key reads

DatabaseCache.get_many uses one bounded query over exact namespaced keys with a single expiry cutoff. Missing and expired values receive the supplied default.
