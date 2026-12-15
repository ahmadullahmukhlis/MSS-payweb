# Implement bounded-size S3 object chunk streaming

Stream S3 objects in chunks of at most 1 MiB; explicitly close early-terminated iterators. No total transfer limit is implied.
