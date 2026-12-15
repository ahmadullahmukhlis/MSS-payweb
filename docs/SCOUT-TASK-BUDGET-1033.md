# Bound Scout task identifiers to signed database-safe integers

Both submitted and returned task identifiers must fit a nonnegative signed 64-bit range. Invalid identifiers are rejected before network requests.
