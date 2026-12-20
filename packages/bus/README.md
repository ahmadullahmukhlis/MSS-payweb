# MSS PyWeb bus

Explicit command dispatcher with registered synchronous handlers and queue integration. Illuminate-inspired companion using the matching core.

Bus dispatches explicitly registered synchronous handlers, or delegates queued dispatch to the matching PyWeb Queue. Register the same queued command in the worker's queue registry separately. Authorization and transaction boundaries remain the caller's responsibility.

Build with `python -m build packages/bus` and install alongside the matching core wheel. Not yet published to PyPI. Full Laravel parity is not claimed.
