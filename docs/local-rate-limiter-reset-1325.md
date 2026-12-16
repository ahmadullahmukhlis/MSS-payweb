# Implement explicit local rate-limit reset

Provide a trusted administrative reset for a single local limiter key without affecting unrelated keys. Never expose this operation to untrusted callers.
