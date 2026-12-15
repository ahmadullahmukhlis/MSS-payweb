# Preserve case-sensitive namespace boundaries during expired cache pruning

Use literal prefix equality for namespace pruning instead of case-insensitive SQLite LIKE matching. Database collation governs equality.
