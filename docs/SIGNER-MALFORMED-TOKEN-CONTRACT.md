# Handle malformed signed tokens without unexpected type errors

Signature verification rejects non-string tokens consistently, rejects malformed expiration types, and signing no longer emits nonstandard non-finite JSON.
