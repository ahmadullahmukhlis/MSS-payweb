# Support optimistic tenant-scoped document field removal

Documents.unset removes allowed fields using the tenant and expected version predicates, incrementing the version on success.
