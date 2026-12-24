from .orm_tools import sync_call

class ExclusiveCallback:
    def __init__(self,leases,name,callback,*,ttl=300,namespace="scheduler-overlap",on_skip=None):
        if not isinstance(name,str) or not 1<=len(name)<=180 or any(ord(c)<33 or ord(c)==127 or c==":" for c in name) or not callable(callback) or type(ttl) is not int or not 1<=ttl<=2592000:raise ValueError("Invalid scheduler lock")
        if not isinstance(namespace,str) or not 1<=len(namespace)<=100 or any(ord(c)<33 or ord(c)==127 or c==":" for c in namespace) or (on_skip is not None and not callable(on_skip)):raise ValueError("Invalid scheduler lock policy")
        if not callable(getattr(leases,"acquire",None)) or not callable(getattr(leases,"release",None)):
            raise TypeError("Expected lease backend")
        self.namespace=namespace
        self.name=name
        self.leases,self.key,self.callback,self.ttl=leases,namespace+":"+name,callback,ttl
        self.on_skip=on_skip
    def __call__(self):
        token=sync_call(self.leases.acquire,self.key,self.ttl)
        if token is None:
            if self.on_skip is not None:sync_call(self.on_skip,self.key)
            return {"skipped":"overlap"}
        try:return sync_call(self.callback)
        finally:sync_call(self.leases.release,self.key,token)

    def lock_name(self):
        return self.name

    def lock_report(self):
        return {"name":self.lock_name(),"key":self.key,"ttl":self.ttl}

    def with_ttl(self,ttl):
        return ExclusiveCallback(self.leases,self.lock_name(),self.callback,ttl=ttl,namespace=self.namespace,on_skip=self.on_skip)

    def with_callback(self,callback):
        return ExclusiveCallback(self.leases,self.lock_name(),callback,ttl=self.ttl,namespace=self.namespace,on_skip=self.on_skip)

    def with_name(self,name):
        return ExclusiveCallback(self.leases,name,self.callback,ttl=self.ttl,namespace=self.namespace,on_skip=self.on_skip)

    def run_with_outcome(self):
        token=sync_call(self.leases.acquire,self.key,self.ttl)
        if token is None:
            if self.on_skip is not None:sync_call(self.on_skip,self.key)
            return {"executed":False,"reason":"overlap"}
        try:return {"executed":True,"result":sync_call(self.callback)}
        finally:sync_call(self.leases.release,self.key,token)

    def run_required(self):
        outcome=self.run_with_outcome()
        if not outcome["executed"]:raise RuntimeError("Scheduler overlap")
        return outcome["result"]

    def run_observed(self,record):
        if not callable(record):raise TypeError("Observer required")
        outcome=self.run_with_outcome()
        sync_call(record,{"name":self.lock_name(),"executed":outcome["executed"]})
        return outcome

    def lease_scope(self):
        from contextlib import contextmanager
        @contextmanager
        def scope():
            token=sync_call(self.leases.acquire,self.key,self.ttl)
            if token is None:raise RuntimeError("Scheduler overlap")
            try:yield
            finally:sync_call(self.leases.release,self.key,token)
        return scope()

    def run_in_scope(self,callback,*args,**kwargs):
        if not callable(callback):raise TypeError("Callback required")
        with self.lease_scope():return sync_call(callback,*args,**kwargs)

def exclusive_lock_inventory(guards):
    if not isinstance(guards,(list,tuple)) or not 1<=len(guards)<=100 or any(not isinstance(g,ExclusiveCallback) for g in guards) or len({g.key for g in guards})!=len(guards) or any(g.leases is not guards[0].leases for g in guards):raise ValueError('Invalid lock inventory')
    return tuple(sorted(guards,key=lambda g:g.key))

def exclusive_lock_keys(guards):
    return tuple(g.key for g in exclusive_lock_inventory(guards))

def exclusive_lock_scope(guards):
    from contextlib import contextmanager,ExitStack
    rows=exclusive_lock_inventory(guards)
    @contextmanager
    def scope():
        with ExitStack() as stack:
            for g in rows:stack.enter_context(g.lease_scope())
            yield tuple(g.key for g in rows)
    return scope()

def exclusive_lock_run(guards,callback):
    from .orm_tools import sync_call
    if not callable(callback):raise TypeError('Expected callback')
    with exclusive_lock_scope(guards):return sync_call(callback)

def exclusive_lock_run_authorized(guards,callback,*,actor,authorize):
    from .orm_tools import sync_call
    rows=exclusive_lock_inventory(guards)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,g.key) is not True for g in rows):raise PermissionError('Lock denied')
    return exclusive_lock_run(rows,callback)

def exclusive_lock_policy(guards):
    return {g.key:g.ttl for g in exclusive_lock_inventory(guards)}

def exclusive_lock_minimum_ttl(guards):
    return min(exclusive_lock_policy(guards).values())

def exclusive_lock_require_ttl(guards,minimum):
    if type(minimum) is not int or minimum<1 or exclusive_lock_minimum_ttl(guards)<minimum:raise ValueError('Insufficient lease TTL')
    return exclusive_lock_inventory(guards)

def exclusive_lock_digest(guards):
    import hashlib,json
    return hashlib.sha256(json.dumps(exclusive_lock_policy(guards),sort_keys=True).encode()).hexdigest()

def exclusive_lock_verify(guards,digest):
    import hmac
    rows=exclusive_lock_inventory(guards)
    if not isinstance(digest,str) or not hmac.compare_digest(exclusive_lock_digest(rows),digest):raise ValueError('Lock policy mismatch')
    return rows
