# Reject duplicate JSON keys and overflowing numeric broadcast values

Redis receive now rejects ambiguous duplicate object keys, including nested objects, and non-finite values created by JSON exponent overflow. Existing valid finite JSON payloads are accepted. Invalid frames remain ignored rather than delivered to consumers.
