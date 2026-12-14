# Add explicit opt-in AI completion failover for transient provider errors

Use only when the application explicitly authorizes sending the current request to each named provider. A maximum of three trusted providers may be attempted. Only connection errors and selected transient HTTP statuses trigger fallback; read timeouts, authentication failures and malformed output do not. This can incur multiple charges and is not an exactly-once request guarantee. Embedding fallback is intentionally excluded because vector spaces may differ.
