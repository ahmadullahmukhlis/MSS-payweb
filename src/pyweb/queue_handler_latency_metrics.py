from time import monotonic

def instrument(handler,record,*,name,clock=monotonic):
    if not callable(handler) or not callable(record) or not name:raise ValueError("Invalid instrumentation")
    def run(payload):
        start=clock()
        outcome="failed"
        try:
            result=handler(payload)
            outcome="completed"
            return result
        finally:
            try:record({"handler":name,"outcome":outcome,"seconds":max(0,clock()-start)})
            except Exception:pass
    return run
