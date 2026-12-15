# Validate stored MongoDB document identity, version and scalar fields

All scalar repository read paths that use _public now validate stored identity prefixes, safe integer versions and scalar field values before producing public data. Malformed persisted data fails closed. A field projection still excludes unselected values. This does not repair existing corrupt documents.
