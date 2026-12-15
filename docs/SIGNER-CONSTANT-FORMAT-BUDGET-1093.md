# Validate signed token envelope size and structure before decoding

Signer validates its URL-safe base64 and hexadecimal MAC envelope and rejects tokens exceeding one MiB before HMAC calculation and decoding. Signing applies the same bound.
