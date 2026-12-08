class ExclusiveCallback:
    def __init__(self,leases,name,callback,*,ttl=300):
        if not isinstance(name,str) or not name or len(name)>180 or not callable(callback) or type(ttl) is not int or ttl<1:raise ValueError("Invalid scheduler lock")
        self.leases,self.key,self.callback,self.ttl=leases,"scheduler-overlap:"+name,callback,ttl
    def __call__(self):
        token=self.leases.acquire(self.key,self.ttl)
        if token is None:return {"skipped":"overlap"}
        try:return self.callback()
        finally:self.leases.release(self.key,token)
