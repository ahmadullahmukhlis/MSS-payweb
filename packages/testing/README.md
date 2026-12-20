# MSS PyWeb testing

Application test helpers and outbound request contract scopes. Illuminate-inspired companion using the matching core.

contract_client(expected) creates a mock-only HTTPX client, never opens a live network connection and verifies all expected calls on successful scope exit. Existing FastAPI override and eventual assertion helpers are re-exported.

Build with `python -m build packages/testing` and install alongside the matching core wheel. Not yet published to PyPI. Full Laravel parity is not claimed.
