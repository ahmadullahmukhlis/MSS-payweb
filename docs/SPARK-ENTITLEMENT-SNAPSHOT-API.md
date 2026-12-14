# Expose authenticated server-derived SaaS capability snapshots

Mount capabilities_router with a resolver that authenticates and derives the billing identifiers from trusted account state. Only explicitly exposed boolean capabilities are returned. Cached decisions may remain stale until expiry; enforce permissions on every protected server operation.
