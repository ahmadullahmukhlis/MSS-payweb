# Reject malformed persisted MongoDB nested query versions

Nested query results now enforce the same safe integer version contract as nested pagination. Invalid database records fail closed; repair corrupt versions explicitly instead of returning unusable optimistic concurrency values.
