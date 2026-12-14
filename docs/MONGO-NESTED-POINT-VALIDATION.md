# Validate optimistic versions when reading nested MongoDB records

Point reads now enforce the same bounded integer version contract as nested document pages and queries. Corrupted records fail closed; callers must repair stored data before attempting optimistic updates.
