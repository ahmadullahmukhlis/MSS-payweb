from time import monotonic
from math import isfinite

def instrument(handler,record,*,name,clock=monotonic):
    if not callable(handler) or not callable(record) or not callable(clock) or not isinstance(name,str) or not 1<=len(name)<=200 or not name.strip():raise ValueError("Invalid instrumentation")
    def stamp():
        try:
            value=clock()
            if type(value) in (int,float) and isfinite(value):return value
        except Exception:pass
        return None
    def run(payload,*args,**kwargs):
        start=stamp()
        outcome="failed"
        try:
            result=handler(payload,*args,**kwargs)
            outcome="completed"
            return result
        finally:
            end=stamp()
            if start is not None and end is not None:
                try:
                    elapsed=end-start
                    if isfinite(elapsed):record({"handler":name,"outcome":outcome,"seconds":max(0,elapsed)})
                except Exception:pass
    return run
