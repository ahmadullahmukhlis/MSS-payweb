from time import monotonic
class ObservedCache:
    def __init__(self,cache,record,*,clock=monotonic):
        if not callable(record):raise TypeError("Recorder required")
        self.cache,self.record,self.clock=cache,record,clock
    def _run(self,operation,*args,**kwargs):
        start=self.clock()
        status="failed"
        try:
            result=getattr(self.cache,operation)(*args,**kwargs)
            status="completed"
            return result
        finally:
            try:self.record({"operation":operation,"status":status,"seconds":max(0,self.clock()-start)})
            except Exception:pass
    def get(self,key,default=None):return self._run("get",key,default)
    def put(self,key,value,ttl=60):return self._run("put",key,value,ttl)
    def forget(self,key):return self._run("forget",key)
