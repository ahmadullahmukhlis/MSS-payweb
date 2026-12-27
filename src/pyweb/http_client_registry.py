"""Named trusted HTTP service factories; only the registry owns its created clients."""
from threading import RLock
import re
from .http_client import ServiceHttp

def _name(name):
    if not isinstance(name,str) or not re.fullmatch(r'[A-Za-z][A-Za-z0-9_.-]{0,79}',name): raise ValueError('Invalid service name')
    return name

class HttpClients:
    def __init__(self):
        self._factories={}
        self._clients={}
        self._resolving=set()
        self._lock=RLock()

    def register(self,name,factory):
        name=_name(name)
        if not callable(factory): raise TypeError('Expected HTTP client factory')
        with self._lock:
            if name in self._factories: raise ValueError('Duplicate HTTP service')
            self._factories[name]=factory
        return self

    def has(self,name):
        with self._lock: return _name(name) in self._factories

    def names(self):
        with self._lock: return tuple(self._factories)

    def resolved(self,name):
        with self._lock: return _name(name) in self._clients

    def client(self,name):
        name=_name(name)
        with self._lock:
            if name not in self._clients:
                if name in self._resolving:
                    raise RuntimeError("Circular HTTP service factory")
                factory = self._factories[name]
                self._resolving.add(name)
                try:
                    from .orm_tools import sync_call
                    client = sync_call(factory)
                    if not isinstance(client, ServiceHttp):
                        raise TypeError("Expected ServiceHttp")
                    self._clients[name] = client
                finally:
                    self._resolving.remove(name)
            return self._clients[name]

    def warm(self,names):
        if not isinstance(names,(tuple,list)) or len(names)>100 or len(set(names))!=len(names): raise ValueError('Invalid service selection')
        with self._lock:
            if any(not self.has(name) for name in names): raise KeyError('Unknown service')
            return {name:self.client(name) for name in names}

    def close(self,name):
        with self._lock:
            name = _name(name)
            if name in self._resolving:
                raise RuntimeError("Cannot close an actively resolving HTTP service")
            client=self._clients.pop(name,None)
            if client is None: return False
            client.close()
            return True

    def unregister(self,name):
        with self._lock:
            name=_name(name)
            if name not in self._factories: return False
            self.close(name)
            del self._factories[name]
            return True

    def close_all(self):
        with self._lock:
            errors=[]
            for name in tuple(self._clients):
                try: self.close(name)
                except Exception as exc: errors.append(exc)
            if errors: raise ExceptionGroup('Failed to close HTTP clients',errors)

    def catalog(self):
        with self._lock: return {name:{'resolved':name in self._clients} for name in self._factories}

    def register_many(self,factories):
        if not isinstance(factories,dict) or len(factories)>100: raise ValueError('Invalid service factories')
        for name,factory in factories.items():
            _name(name)
            if not callable(factory): raise TypeError('Expected HTTP client factory')
        with self._lock:
            if set(factories)&self._factories.keys(): raise ValueError('Duplicate HTTP service')
            self._factories.update(factories)
        return self

    def register_if_missing(self,name,factory):
        name=_name(name)
        if not callable(factory): raise TypeError('Expected HTTP client factory')
        with self._lock:
            if name in self._factories: return False
            self._factories[name]=factory
            return True

    def resolved_names(self):
        with self._lock: return tuple(self._clients)

    def unresolved_names(self):
        with self._lock: return tuple(n for n in self._factories if n not in self._clients)

    def require_names(self,names):
        if not isinstance(names,(tuple,list)) or len(names)>100: raise ValueError('Invalid service selection')
        checked=tuple(_name(n) for n in names)
        if len(set(checked))!=len(checked): raise ValueError('Duplicate service names')
        with self._lock:
            if any(n not in self._factories for n in checked): raise KeyError('Unknown service')
        return checked

    def close_many(self,names):
        with self._lock:
            checked=self.require_names(names)
            return {n:self.close(n) for n in checked}

    def unregister_many(self,names):
        with self._lock:
            checked=self.require_names(names)
            return {n:self.unregister(n) for n in checked}

    def replace_factory(self,name,factory):
        name=_name(name)
        if not callable(factory): raise TypeError('Expected HTTP client factory')
        with self._lock:
            if name not in self._factories: raise KeyError(name)
            self.close(name)
            self._factories[name]=factory
        return self

    def clear(self):
        with self._lock:
            if self._resolving:
                raise RuntimeError('Cannot clear actively resolving HTTP services')
            self.close_all()
            self._factories.clear()

    def is_empty(self):
        with self._lock: return not self._factories

    def count(self):
        with self._lock: return len(self._factories)

    def resolved_count(self):
        with self._lock: return len(self._clients)

    def unresolved_count(self):
        with self._lock: return len(self._factories)-len(self._clients)

    def has_all(self,*names):
        checked=tuple(map(_name,names))
        with self._lock: return all(n in self._factories for n in checked)

    def has_any(self,*names):
        checked=tuple(map(_name,names))
        with self._lock: return any(n in self._factories for n in checked)

    def missing_names(self,*names):
        checked=tuple(map(_name,names))
        with self._lock: return tuple(n for n in checked if n not in self._factories)

    def warm_all(self):
        with self._lock: return self.warm(self.names())

    def warm_unresolved(self):
        with self._lock: return self.warm(self.unresolved_names())

    def restart(self,name):
        with self._lock:
            self.require_names([name]); self.close(name)
            return self.client(name)

    def registered_factory(self,name):
        with self._lock: return self._factories[_name(name)]

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        self.close_all()

    def resolving_names(self):
        with self._lock:
            return tuple(name for name in self._factories if name in self._resolving)


def http_service_selection(registry,names):
    return registry.require_names(names)

def http_service_policy(registry,allowed):
    return frozenset(http_service_selection(registry,allowed))

def http_service_authorize(registry,names,*,actor,authorize):
    from .orm_tools import sync_call
    names=http_service_selection(registry,names)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,name) is not True for name in names):raise PermissionError("HTTP service denied")
    return names

def http_service_resolve(registry,name,*,actor,authorize):
    http_service_authorize(registry,[name],actor=actor,authorize=authorize)
    return registry.client(name)

def http_service_warm_authorized(registry,names,*,actor,authorize):
    return registry.warm(http_service_authorize(registry,names,actor=actor,authorize=authorize))

def http_service_contract(registry,required):
    if not isinstance(required,dict) or not 1<=len(required)<=100 or any(not callable(v) for v in required.values()):raise ValueError("Invalid service contracts")
    http_service_selection(registry,list(required))
    return dict(required)

def http_service_validate(registry,required):
    from .orm_tools import sync_call
    required=http_service_contract(registry,required)
    return {name:sync_call(check,registry.client(name)) is True for name,check in required.items()}

def http_service_require(registry,required):
    result=http_service_validate(registry,required)
    if not all(result.values()):raise RuntimeError("HTTP service contract failed")
    return result

def http_service_scope(factories):
    from contextlib import contextmanager
    @contextmanager
    def scope():
        registry=HttpClients();registry.register_many(factories)
        try:yield registry
        finally:registry.close_all()
    return scope()

def http_service_dependency(registry,name,authorize,current_user):
    from fastapi import Depends,HTTPException
    http_service_selection(registry,[name])
    if not callable(authorize) or not callable(current_user):raise TypeError("Expected callbacks")
    def dependency(user=Depends(current_user)):
        if user is None:raise HTTPException(401,"Authentication required")
        try:return http_service_resolve(registry,name,actor=user,authorize=authorize)
        except PermissionError:raise HTTPException(403,"HTTP service denied") from None
    return dependency

def service_lease_registry(registry):
    from threading import RLock
    if not isinstance(registry,HttpClients):raise TypeError("Expected registry")
    return {"registry":registry,"leases":{},"retired":set(),"lock":RLock()}

def service_lease_acquire(state,name):
    name=_name(name)
    with state["lock"]:
        if name in state["retired"]:raise RuntimeError("Service retired")
        client=state["registry"].client(name)
        state["leases"][name]=state["leases"].get(name,0)+1
        return client

def service_lease_release(state,name):
    with state["lock"]:
        count=state["leases"].get(name,0)
        if not count:raise RuntimeError("No active lease")
        if count>1:state["leases"][name]=count-1
        else:
            del state["leases"][name]
            if name in state["retired"]:state["registry"].close(name)
        return count-1

def service_lease_scope(state,name):
    from contextlib import contextmanager
    @contextmanager
    def scope():
        client=service_lease_acquire(state,name)
        try:yield client
        finally:service_lease_release(state,name)
    return scope()

def service_lease_retire(state,name):
    with state["lock"]:
        state["registry"].require_names([name]);state["retired"].add(name)
        if not state["leases"].get(name):state["registry"].close(name)
        return not state["leases"].get(name)

def service_lease_reactivate(state,name):
    with state["lock"]:
        if name not in state["retired"] or state["leases"].get(name):raise RuntimeError("Service not retired or still leased")
        state["retired"].remove(name)
        return name

def service_lease_report(state):
    with state["lock"]:
        return {"active":dict(state["leases"]),"retired":tuple(sorted(state["retired"]))}

def service_lease_call(state,name,callback):
    from .orm_tools import sync_call
    with service_lease_scope(state,name) as client:return sync_call(callback,client)

def service_lease_authorized(state,name,*,actor,authorize):
    http_service_authorize(state["registry"],[name],actor=actor,authorize=authorize)
    return service_lease_scope(state,name)

def service_lease_shutdown(state):
    with state["lock"]:
        return {name:service_lease_retire(state,name) for name in state["registry"].names()}
