from time import monotonic

def observed_callback(callback,record,*,name,clock=monotonic):
    if not callable(callback) or not callable(record) or not isinstance(name,str) or not name:raise ValueError("Invalid observer")
    def run(*args,**kwargs):
        start=clock()
        status="failed"
        try:
            result=callback(*args,**kwargs)
            status="completed"
            return result
        finally:
            try:record({"name":name,"status":status,"duration_seconds":max(0,clock()-start)})
            except Exception:pass
    return run
