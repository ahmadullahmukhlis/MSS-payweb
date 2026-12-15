# Implement scoped SQL cache batch invalidation

Delete up to 500 distinct fully qualified keys in a single SQL transaction, including expired rows. The result counts deleted rows.
