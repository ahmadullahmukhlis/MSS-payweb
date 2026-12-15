# Implement local cache batch reads with a consistent expiry snapshot

Local Cache.get_many reads up to 500 distinct keys under one lock, preserving explicit null values and returning the supplied default for missing or expired entries.
