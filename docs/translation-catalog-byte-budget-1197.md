# Bound translation catalog file size before JSON parsing

Reject translation catalogs larger than 4 MiB before decoding and parsing, without caching failed loads.
