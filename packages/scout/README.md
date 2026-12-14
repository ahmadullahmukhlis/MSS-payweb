# MSS PyWeb scout
Search indexing and scoped ORM hydration. Run python -m build packages/scout, then install the companion and matching core wheel. The companion exposes existing implementations, not independent duplicated code. Configure application authorization, infrastructure, and migrations explicitly. This package is not yet published to PyPI.

## Integrated runtime APIs

The matching companion now exports `SearchSync`, `enqueue_batch`, `import_checkpoint`, `search_router`, `delete_documents`, `configure_index` directly. These are the same core implementations; existing trusted scopes, provider verification, and authorization requirements still apply. Consult the corresponding core service documentation before deployment.
