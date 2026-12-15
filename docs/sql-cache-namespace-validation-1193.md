# Prevent ambiguous SQL cache namespace collisions

Reject ambiguous namespace separators and control characters before database access. Existing simple namespaces remain compatible; colon-containing namespaces require migration.
