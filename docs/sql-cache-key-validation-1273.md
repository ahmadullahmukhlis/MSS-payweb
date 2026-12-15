# Reject malformed shared cache keys before SQL access

Validate shared cache keys consistently, rejecting empty names, non-string keys and control characters before qualification.
