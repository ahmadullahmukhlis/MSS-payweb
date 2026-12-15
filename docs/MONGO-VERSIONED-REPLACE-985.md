# Implement optimistic full document replacement with tenant isolation

Documents.replace atomically replaces the application's allowed fields for a single tenant identity and expected version. Omitted application fields are removed; the version increments only on a match.
