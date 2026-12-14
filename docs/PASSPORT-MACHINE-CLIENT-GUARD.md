# Add machine-client allowlist restrictions on scoped API routes

Use Depends(require_machine_clients(credentials, ['billing-worker'], 'reports:read')) on server-to-server API routes. The existing machine-token dependency validates expiry and current scope configuration before checking the allowed client IDs. This does not replace resource-level authorization. Configure client identities at startup; changes require rebuilding the route dependency.
