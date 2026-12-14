# Expose authenticated transactional Nova bulk action endpoint

Mount bulk_router using the same registered actions and authentication as the single-record endpoint. Cookie-authenticated mutations require CSRF protection. All selected records are authorized and processed in one database transaction. Handlers must not commit independently or cause irreversible external effects.
