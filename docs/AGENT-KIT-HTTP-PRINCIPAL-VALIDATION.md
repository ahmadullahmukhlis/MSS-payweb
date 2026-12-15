# Enforce authenticated integer owner IDs across Agent Kit HTTP operations

All synchronous Agent Kit HTTP operations now validate a positive signed-64-bit integer account identity from the authentication dependency before admission or storage access. This aligns with the queued job owner contract. Cookie-based deployments still require CSRF protection.
