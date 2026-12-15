# S3 media type regression

Repair malformed MIME regular expressions in both upload paths; accept simple type/subtype tokens and reject line breaks before upload.


The presigned PUT path uses the same bounded media type validation.
