# Add atomic owner-scoped personal access token rotation

Require a freshly authenticated owner and an explicit rotation policy. Rotate the same token identity without increasing expiry or granting new abilities. Return the new credential once; never log it. A concurrent rotation can invalidate a previously returned replacement, so serialize requests in clients. This helper is not mounted publicly.
