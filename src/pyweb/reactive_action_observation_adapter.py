from time import monotonic
def observed_action(handler,record,*,component,action,clock=monotonic):
    if not callable(handler) or not callable(record) or not component or not action:raise ValueError("Invalid observer")
    def run(user,data):
        start=clock()
        status="failed"
        try:
            value=handler(user,data)
            status="completed"
            return value
        finally:
            try:record({"component":component,"action":action,"status":status,"seconds":max(0,clock()-start)})
            except Exception:pass
    return run
