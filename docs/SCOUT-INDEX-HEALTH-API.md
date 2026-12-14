# Expose authorized Scout index health and scoped task status API

Mount status_router for a trusted index. Policies receive actor, operation, index and optional task ID; permit only tasks the caller may inspect. The core task lookup also verifies provider index ownership. No provider credentials or error payloads are returned.
