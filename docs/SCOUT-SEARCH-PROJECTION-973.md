# Add per-query allowlisted field projection to Scout search

MeiliEngine.search accepts an optional fields list or tuple containing id and a unique subset of the configured catalog. The same projection is sent to the provider and applied locally to returned hits. Omitting fields preserves existing behavior.
