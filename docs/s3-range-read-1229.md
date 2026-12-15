# Implement bounded S3 byte-range reads

Read up to 16 MiB via a validated S3 Range response, reject unexpected range metadata or lengths, and close the response body. Zero-length reads do not issue a request.
