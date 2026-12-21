# Add container lifetime readiness

Module: `pyweb.container_binding_lifetime_inventory`.

- `binding_counts(container)`
- `binding_keys_for(container,lifetime)`
- `binding_missing(container,keys)`
- `require_bindings(container,keys)`
- `binding_readiness(container,keys)`
- `resolve_required_bindings(container,keys)`
- `binding_uninitialized(container,*,lifetime=None)`
- `warm_singletons(container)`
- `binding_inventory_diff(previous,current)`
- `binding_lifetime_gate(container,requirements)`

Regression tests provide usage examples. CI execution pending.
