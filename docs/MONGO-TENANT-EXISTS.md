# Add tenant-scoped document existence checks

Documents.exists(identity) uses the existing tenant identity scope and fetches only the internal ID, returning a boolean without loading document fields.
