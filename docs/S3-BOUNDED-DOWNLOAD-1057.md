# Implement bounded private S3 downloads with guaranteed body closure

S3Storage.get_bounded enforces the requested maximum across incremental reads and closes the response body on success or failure. Prefix isolation remains unchanged.
