from contextlib import contextmanager
from .container import Container
from collections.abc import Mapping

def _overrides(values,*,factories=False):
    if not isinstance(values,Mapping) or len(values)>100:raise ValueError("Invalid overrides")
    rows=dict(values)
    for key,value in rows.items():
        if key is None or isinstance(key,str) and not key.strip():raise ValueError("Invalid override key")
        if factories and not callable(value):raise ValueError("Invalid override factory")
    return rows

@contextmanager
def isolated_container(parent,overrides,*,inherit_instances=False):
    rows=_overrides(overrides)
    child=clone_container(parent,inherit_instances=inherit_instances)
    for key,value in rows.items():child.instance(key,value)
    with child.scope():yield child

def clone_container(parent,*,inherit_instances=True):
    if not isinstance(parent,Container) or type(inherit_instances) is not bool: raise TypeError("Invalid container options")
    child=Container()
    with parent._lock:
        child._bindings=dict(parent._bindings)
        child._instances=dict(parent._instances) if inherit_instances else {k:v for k,v in parent._instances.items() if k not in parent._bindings}
    return child

def container_override_instances(parent,overrides):
    rows=_overrides(overrides)
    child=clone_container(parent,inherit_instances=False)
    for k,v in rows.items():child.instance(k,v)
    return child

def container_override_factories(parent,overrides,*,lifetime="transient"):
    rows=_overrides(overrides,factories=True)
    if lifetime not in ("transient","singleton","scoped"):raise ValueError("Invalid lifetime")
    child=clone_container(parent,inherit_instances=False)
    for k,v in rows.items():child.bind(k,v,singleton=lifetime=="singleton",scoped=lifetime=="scoped")
    return child

def container_without(parent,keys):
    child=clone_container(parent,inherit_instances=False)
    for key in child._selected_keys(keys): child.unbind(key)
    return child

def container_only(parent,keys):
    child=clone_container(parent,inherit_instances=False); keys=child._selected_keys(keys)
    child.require_bound(*keys)
    for k in child.keys():
        if k not in keys: child.unbind(k)
    return child

def container_catalog_diff(before,after):
    if not isinstance(before,Container) or not isinstance(after,Container): raise TypeError("Expected containers")
    a,b=before.catalog(),after.catalog()
    return {"added":tuple(k for k in b if k not in a),"removed":tuple(k for k in a if k not in b),"changed":tuple(k for k in a if k in b and a[k]!=b[k])}

def container_resolve_isolated(parent,keys,*,overrides=None):
    with isolated_container(parent,{} if overrides is None else overrides) as child: return child.resolve_many(keys)

def container_call_isolated(parent,callback,*,arguments=None,overrides=None):
    with isolated_container(parent,{} if overrides is None else overrides) as child: return child.call(callback,arguments=arguments)

def container_build_isolated(parent,cls,*,arguments=None,overrides=None):
    with isolated_container(parent,{} if overrides is None else overrides) as child: return child.build(cls,arguments=arguments)

def container_require_contract(parent,requirements):
    if not isinstance(requirements,dict) or len(requirements)>100 or any(not isinstance(t,type) for t in requirements.values()): raise ValueError("Invalid contract")
    with isolated_container(parent,{}) as child:
        values=child.resolve_many(list(requirements))
        if any(not isinstance(values[k],t) for k,t in requirements.items()): raise TypeError("Service contract mismatch")
        return values

@contextmanager
def container_override_scope(parent,*,instances=None,factories=None,singletons=None,scoped=None):
    """Build isolated mixed-lifetime bindings, refusing overlapping override keys."""
    groups=[_overrides({} if instances is None else instances),
            *(_overrides({} if values is None else values,factories=True) for values in (factories,singletons,scoped))]
    seen=set()
    for rows in groups:
        if seen&rows.keys():raise ValueError("Conflicting override keys")
        seen.update(rows)
    if len(seen)>100:raise ValueError("Override budget exceeded")
    child=clone_container(parent,inherit_instances=False)
    for k,v in groups[0].items():child.instance(k,v)
    for lifetime,rows in zip(("transient","singleton","scoped"),groups[1:]):
        for k,v in rows.items():child.bind(k,v,singleton=lifetime=="singleton",scoped=lifetime=="scoped")
    with child.scope():yield child
