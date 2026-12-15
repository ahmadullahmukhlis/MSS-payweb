# Support shallow S3 file listing with provider delimiters

S3Storage.list_page optionally lists immediate files using the provider delimiter, filtering deeper keys defensively and preserving opaque continuation tokens.
