# Fix SQLite case-insensitive cache namespace deletion

Replace LIKE-based namespace deletion with literal prefix equality, avoiding SQLite's default case-insensitive LIKE semantics. Database collation still governs equality.
