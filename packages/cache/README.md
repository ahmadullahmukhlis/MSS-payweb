# MSS PyWeb cache

Local and distributed caches with bounded namespace access. Laravel Illuminate-inspired companion distribution using the matching core.

Namespace(Cache(), 'shop') provides explicit key prefix isolation over existing local, Redis and database adapters. This is not a tenant authorization boundary. Use trusted namespace selection and configure backend-specific dependencies.

Build with `python -m build packages/cache`. Install with matching core wheel. Not published to PyPI. Full Laravel parity is not claimed.
