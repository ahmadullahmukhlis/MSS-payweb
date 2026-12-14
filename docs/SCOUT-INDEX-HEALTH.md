# Add policy-gated Meilisearch index health and document statistics

Use index_health(engine, operator, authorize) for the trusted index. It returns document counts, indexing state and allowlisted field counts. These are provider statistics, not authoritative business row counts or availability guarantees. Do not grant ordinary users access to aggregate data from shared indexes.
