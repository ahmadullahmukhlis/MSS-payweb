# Reject encoded path traversal and separator ambiguity in service URLs

Service paths reject percent-decoded traversal segments, separators, control characters and nested percent encoding, while allowing ordinary encoded Unicode path segments. This is intentionally stricter than general-purpose URL handling.
