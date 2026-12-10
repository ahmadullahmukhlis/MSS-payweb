from time import monotonic
class ObservedProvider:
    def __init__(self,provider,record,*,clock=monotonic):
        if not callable(record):raise TypeError("Recorder required")
        self.provider,self.record,self.clock=provider,record,clock
    def _run(self,operation,value):
        start=self.clock()
        outcome="failed"
        try:
            result=getattr(self.provider,operation)(value)
            outcome="completed"
            return result
        finally:
            try:self.record({"operation":operation,"outcome":outcome,"seconds":max(0,self.clock()-start)})
            except Exception:pass
    def embed(self,text):return self._run("embed",text)
    def complete(self,messages):return self._run("complete",messages)
