# MSS PyWeb passport
OAuth2 application and machine credential management. Run python -m build packages/passport, then install the companion and matching core wheel. The companion exposes existing implementations, not independent duplicated code. Configure application authorization, infrastructure, and migrations explicitly. This package is not yet published to PyPI.

## Integrated runtime APIs

The matching companion now exports `MachineClientAdmin`, `require_machine_clients` directly. These are the same core implementations; existing trusted scopes, provider verification, and authorization requirements still apply. Consult the corresponding core service documentation before deployment.
