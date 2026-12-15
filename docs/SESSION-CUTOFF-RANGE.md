# Bound session cleanup cutoff to signed database integer range

Expired session cleanup rejects timestamps outside signed 64-bit range before opening a transaction.
