# Implement bounded Redis cache batch invalidation

Delete up to 500 distinct prefixed keys in one Redis DELETE, returning the server's removal count. A clustered Redis deployment may require compatible hash slots.
