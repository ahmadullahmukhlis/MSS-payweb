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
