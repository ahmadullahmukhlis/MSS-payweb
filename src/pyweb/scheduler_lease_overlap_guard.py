class ExclusiveCallback:
    def __init__(self,leases,name,callback,*,ttl=300,namespace="scheduler-overlap",on_skip=None):
        if not isinstance(name,str) or not 1<=len(name)<=180 or any(ord(c)<33 or ord(c)==127 or c==":" for c in name) or not callable(callback) or type(ttl) is not int or not 1<=ttl<=2592000:raise ValueError("Invalid scheduler lock")
        if not isinstance(namespace,str) or not 1<=len(namespace)<=100 or any(ord(c)<33 or ord(c)==127 or c==":" for c in namespace) or (on_skip is not None and not callable(on_skip)):raise ValueError("Invalid scheduler lock policy")
        self.leases,self.key,self.callback,self.ttl=leases,namespace+":"+name,callback,ttl
        self.on_skip=on_skip
    def __call__(self):
        token=self.leases.acquire(self.key,self.ttl)
        if token is None:
            if self.on_skip is not None:self.on_skip(self.key)
            return {"skipped":"overlap"}
        try:return self.callback()
        finally:self.leases.release(self.key,token)

    def lock_name(self):
        return self.key[len("scheduler-overlap:"):]

    def lock_report(self):
        return {"name":self.lock_name(),"key":self.key,"ttl":self.ttl}

    def with_ttl(self,ttl):
        return ExclusiveCallback(self.leases,self.lock_name(),self.callback,ttl=ttl)

    def with_callback(self,callback):
        return ExclusiveCallback(self.leases,self.lock_name(),callback,ttl=self.ttl)

    def with_name(self,name):
        return ExclusiveCallback(self.leases,name,self.callback,ttl=self.ttl)

    def run_with_outcome(self):
        token=self.leases.acquire(self.key,self.ttl)
        if token is None:return {"executed":False,"reason":"overlap"}
        try:return {"executed":True,"result":self.callback()}
        finally:self.leases.release(self.key,token)

    def run_required(self):
        outcome=self.run_with_outcome()
        if not outcome["executed"]:raise RuntimeError("Scheduler overlap")
        return outcome["result"]

    def run_observed(self,record):
        if not callable(record):raise TypeError("Observer required")
        outcome=self.run_with_outcome()
        record({"name":self.lock_name(),"executed":outcome["executed"]})
        return outcome

    def lease_scope(self):
        from contextlib import contextmanager
        @contextmanager
        def scope():
            token=self.leases.acquire(self.key,self.ttl)
            if token is None:raise RuntimeError("Scheduler overlap")
            try:yield
            finally:self.leases.release(self.key,token)
        return scope()

    def run_in_scope(self,callback,*args,**kwargs):
        if not callable(callback):raise TypeError("Callback required")
        with self.lease_scope():return callback(*args,**kwargs)

