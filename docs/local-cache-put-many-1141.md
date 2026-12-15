# Implement atomic local cache batch writes

Cache.put_many validates a bounded mapping and publishes all entries under one lock with the same expiration timestamp.
