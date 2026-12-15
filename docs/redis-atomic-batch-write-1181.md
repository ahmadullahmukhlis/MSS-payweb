# Implement Redis transactional cache batch writes

Pre-serialize up to 500 cache values and execute Redis writes in a transaction with a common TTL. Redis transactions do not roll back individual runtime command errors; clustered keys must share a hash slot.
