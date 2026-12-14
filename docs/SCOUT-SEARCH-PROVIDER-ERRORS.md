# Normalize malformed Scout provider responses and HTTP failures at search boundary

The search HTTP route uses a shared failure boundary to return safe errors rather than provider details. Timeouts return 504, provider failures and malformed responses return 502, and policy denials return 403. Caller-side query validation remains separate.
