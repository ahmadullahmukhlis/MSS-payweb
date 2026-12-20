# MSS PyWeb routing

REST routing, scoped bindings and route contract auditing. Laravel Illuminate-inspired companion distribution using the matching core.

audit_routes(router) reports duplicate names and exact method/path conflicts for directly registered HTTP routes. It does not detect semantically overlapping dynamic paths, deferred included routers, or authorize access. Use model_binding with an explicit authenticated row scope.

Build with `python -m build packages/routing`. Install with matching core wheel. Not yet published to PyPI. Full Laravel parity is not claimed.
