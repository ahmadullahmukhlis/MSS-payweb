# Implement bounded S3 batch deletion with per-object error reporting

S3Storage.delete_many validates up to 1000 distinct scoped keys before requesting deletion. Provider-reported successes and errors are returned separately; S3 batch deletion is not transactional.
