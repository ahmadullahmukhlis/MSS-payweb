# Validate queue retry identifiers before storage access

Retry operations reject booleans, strings and out-of-range job IDs before opening a database transaction.
