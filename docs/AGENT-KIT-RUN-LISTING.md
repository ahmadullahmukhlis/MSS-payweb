# Add owner-scoped agent run inventory and retention operations

Use the authenticated owner's trusted ID, not a request-supplied owner. Run inventory exposes only metadata, and deletion only affects completed or failed runs belonging to that owner. Active runs cannot be deleted by this service.
