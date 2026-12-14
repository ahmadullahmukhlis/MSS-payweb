# Add bounded tenant-scoped pagination for typed nested documents

Use nested_page(store, after=cursor, limit=20) with a server-resolved tenant and an existing strict NestedDocuments schema. Pages use immutable document IDs, validate returned data and do not expose foreign tenant records. Create an index on tenant and _id for production. Concurrent modifications can change later pages.
