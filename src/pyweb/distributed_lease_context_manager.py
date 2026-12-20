from contextlib import contextmanager

class LeaseUnavailable(RuntimeError):pass

@contextmanager
def lease_scope(leases,key,*,ttl=30):
    if not isinstance(key,str) or not key or type(ttl) is not int or ttl<1:raise ValueError("Invalid lease")
    token=leases.acquire(key,ttl)
    if token is None:raise LeaseUnavailable("Lease unavailable")
    try:yield token
    finally:leases.release(key,token)

def validate_lease(key,ttl):
    if not isinstance(key,str) or not 1<=len(key)<=512 or type(ttl) is not int or not 1<=ttl<=86400:raise ValueError("Invalid lease")
    return key,ttl

def validate_keys(keys,ttl):
    if not isinstance(keys,(tuple,list)) or not 1<=len(keys)<=100:raise ValueError("Invalid key selection")
    normalized=[validate_lease(k,ttl)[0] for k in keys]
    if len(set(normalized))!=len(normalized):raise ValueError("Duplicate lease key")
    return tuple(sorted(normalized))

def try_lease(leases,key,*,ttl=30):
    validate_lease(key,ttl)
    return leases.acquire(key,ttl)

def require_lease(leases,key,*,ttl=30):
    token=try_lease(leases,key,ttl=ttl)
    if token is None:raise LeaseUnavailable("Lease unavailable")
    return token

@contextmanager
def multi_lease_scope(leases,keys,*,ttl=30):
    from contextlib import ExitStack
    keys=validate_keys(keys,ttl)
    with ExitStack() as stack:
        tokens={key:stack.enter_context(lease_scope(leases,key,ttl=ttl)) for key in keys}
        yield tokens

def run_leased(leases,key,callback,*,ttl=30):
    if not callable(callback):raise TypeError("Callback required")
    validate_lease(key,ttl)
    with lease_scope(leases,key,ttl=ttl):return callback()

def run_multi_leased(leases,keys,callback,*,ttl=30):
    if not callable(callback):raise TypeError("Callback required")
    with multi_lease_scope(leases,keys,ttl=ttl):return callback()

def run_if_available(leases,key,callback,*,ttl=30):
    if not callable(callback):raise TypeError("Callback required")
    token=try_lease(leases,key,ttl=ttl)
    if token is None:return {"executed":False}
    try:return {"executed":True,"result":callback()}
    finally:leases.release(key,token)

def lease_key(namespace,identity):
    import hashlib,re
    if not isinstance(namespace,str) or not re.fullmatch("[a-z][a-z0-9_-]{0,31}",namespace) or not isinstance(identity,str) or not 1<=len(identity)<=1024:raise ValueError("Invalid lease identity")
    return namespace+":"+hashlib.sha256(identity.encode()).hexdigest()

def lease_plan(keys,*,ttl=30):
    keys=validate_keys(keys,ttl)
    return {"keys":keys,"count":len(keys),"ttl":ttl}

