from time import monotonic

def listen_observed(events,name,listener,record,*,clock=monotonic):
    if not callable(listener) or not callable(record):raise TypeError("Callbacks required")
    def receive(payload):
        start=clock()
        outcome="failed"
        try:
            result=listener(payload)
            outcome="completed"
            return result
        finally:
            try:record({"event":name,"outcome":outcome,"seconds":max(0,clock()-start)})
            except Exception:pass
    events.listen(name,receive)
    return receive
