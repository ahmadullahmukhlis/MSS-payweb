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

def lease_acquire_retry(leases,key,*,ttl=30,attempts=3,pause=None,delay=0.05):
    import time,math
    validate_lease(key,ttl)
    if type(attempts) is not int or not 1<=attempts<=1000 or type(delay) not in (int,float) or not math.isfinite(delay) or not 0<=delay<=5: raise ValueError("Invalid retry policy")
    pause=time.sleep if pause is None else pause
    if not callable(pause): raise TypeError("Expected pause callback")
    for i in range(attempts):
        token=leases.acquire(key,ttl)
        if token is not None: return token
        if i+1<attempts: pause(delay)
    raise LeaseUnavailable("Lease unavailable")

def lease_retry_scope(leases,key,**options):
    @contextmanager
    def scoped():
        token=lease_acquire_retry(leases,key,**options)
        try: yield token
        finally: leases.release(key,token)
    return scoped()

def lease_run_retry(leases,key,callback,**options):
    from .orm_tools import sync_call
    if not callable(callback): raise TypeError("Expected callback")
    with lease_retry_scope(leases,key,**options) as token: return sync_call(callback,token)

def lease_try_many(leases,keys,*,ttl=30):
    keys=validate_keys(keys,ttl); tokens={}
    try:
        for key in keys:
            token=leases.acquire(key,ttl)
            if token is None: return None
            tokens[key]=token
        return dict(tokens)
    finally:
        if len(tokens)!=len(keys):
            for key,token in reversed(tuple(tokens.items())): leases.release(key,token)

def lease_release_many(leases,tokens):
    if not isinstance(tokens,dict) or len(tokens)>100 or any(not isinstance(k,str) or not k or v is None for k,v in tokens.items()): raise ValueError("Invalid tokens")
    errors=[]; released={}
    for key,token in reversed(tuple(tokens.items())):
        try: released[key]=leases.release(key,token)
        except Exception as exc: errors.append(exc)
    if errors: raise ExceptionGroup("Lease release failures",errors)
    return released

def lease_optional_many_scope(leases,keys,*,ttl=30):
    @contextmanager
    def scoped():
        tokens=lease_try_many(leases,keys,ttl=ttl)
        try: yield tokens
        finally:
            if tokens is not None: lease_release_many(leases,tokens)
    return scoped()

def lease_run_optional_many(leases,keys,callback,*,ttl=30):
    from .orm_tools import sync_call
    if not callable(callback): raise TypeError("Expected callback")
    with lease_optional_many_scope(leases,keys,ttl=ttl) as tokens:
        return {"executed":False} if tokens is None else {"executed":True,"result":sync_call(callback,dict(tokens))}

def lease_scoped_key(namespace,*components):
    from .cache_key_component_codec import key_encode
    return lease_key(namespace,key_encode(components))

def lease_authorized_scope(leases,key,*,actor,authorize,ttl=30):
    from .orm_tools import sync_call
    validate_lease(key,ttl)
    if actor is None or not callable(authorize) or sync_call(authorize,actor,key) is not True: raise PermissionError("Lease denied")
    return lease_scope(leases,key,ttl=ttl)

def lease_run_authorized(leases,key,callback,*,actor,authorize,ttl=30):
    from .orm_tools import sync_call
    if not callable(callback): raise TypeError("Expected callback")
    with lease_authorized_scope(leases,key,actor=actor,authorize=authorize,ttl=ttl) as token: return sync_call(callback,token)
