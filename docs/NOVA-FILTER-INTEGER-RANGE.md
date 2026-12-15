# Bound integer filters to portable signed database range

Integer resource filters are bounded to the signed 64-bit range before SQL execution, avoiding backend-specific overflow exceptions. Booleans remain distinct from integers.
