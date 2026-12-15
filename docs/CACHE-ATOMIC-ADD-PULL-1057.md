# Implement atomic local cache add and pull operations

Local Cache.add conditionally inserts under the existing lock, including expired entries. Cache.pull atomically retrieves and removes an unexpired entry. Neither operation is distributed.
