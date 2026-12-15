# Implement paginated S3 directory prefix listing

S3Storage.directories_page uses delimiter-based provider pagination and returns immediate scoped prefixes. S3 directories are virtual and continuation tokens remain opaque.
