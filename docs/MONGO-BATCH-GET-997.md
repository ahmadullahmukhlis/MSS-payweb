# Implement bounded tenant-scoped multi-document retrieval

Documents.get_many fetches up to 100 distinct IDs with a mandatory tenant predicate and configured projection, skips missing rows and preserves caller order.
