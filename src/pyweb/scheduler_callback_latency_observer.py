from time import monotonic
from math import isfinite

def observed_callback(callback,record,*,name,clock=monotonic):
    if not callable(callback) or not callable(record) or not callable(clock) or not isinstance(name,str) or not 1<=len(name)<=200 or not name.strip():raise ValueError("Invalid observer")
    def stamp():
        try:
            value=clock()
            if type(value) in (float,int) and isfinite(value):return value
        except Exception:pass
        return None
    def run(*args,**kwargs):
        start=stamp()
        status="failed"
        try:
            result=callback(*args,**kwargs)
            status="completed"
            return result
        finally:
            end=stamp()
            if start is not None and end is not None:
                try:
                    elapsed=end-start
                    if isfinite(elapsed):record({"name":name,"status":status,"duration_seconds":max(0,elapsed)})
                except Exception:pass
    return run
