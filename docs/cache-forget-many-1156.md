# Implement atomic local cache batch invalidation

Invalidate at most 500 distinct keys under one lock; count live entries removed.
