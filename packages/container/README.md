# MSS PyWeb container

Dependency injection, lifetime policies and managed scopes. Laravel Illuminate-inspired companion distribution using the matching core.

binding_contract(container, {'db': 'singleton'}) checks expected registrations without invoking factories. Exposes the core's scoped, transient and singleton container plus managed resource scope; it does not attempt to verify runtime dependency construction.

Build with `python -m build packages/container`. Install with matching core wheel. Not yet published to PyPI. Full Laravel parity is not claimed.
