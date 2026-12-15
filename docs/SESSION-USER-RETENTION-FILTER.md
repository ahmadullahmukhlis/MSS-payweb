# Add optional user-scoped expired browser session pruning

Trusted maintenance callers can pass user_id to prune expired sessions only for that user. Both selection and deletion retain the owner and expiration predicates.
