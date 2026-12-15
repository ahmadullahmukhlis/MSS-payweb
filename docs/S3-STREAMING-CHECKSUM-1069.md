# Implement streaming S3 SHA-256 checksum

S3Storage.checksum calculates a SHA-256 digest over the object's content rather than interpreting the provider ETag as a checksum. It closes the body even on read errors.
