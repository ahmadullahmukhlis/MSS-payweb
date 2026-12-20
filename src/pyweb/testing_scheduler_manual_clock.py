from threading import RLock
class ManualClock:
    def __init__(self,start=0):
        if type(start) is not int or not 0<=start<2**63:raise ValueError("Invalid start")
        self.current=start
        self._lock=RLock()
    def __call__(self):
        with self._lock:return self.current
    def advance(self,seconds):
        if type(seconds) is not int or seconds<0:raise ValueError("Invalid advance")
        with self._lock:
            if self.current+seconds>=2**63:raise ValueError("Clock overflow")
            self.current+=seconds
            return self.current
    def advance_to(self,stamp):
        if type(stamp) is not int or not 0<=stamp<2**63:raise ValueError("Invalid timestamp")
        with self._lock:
            if stamp<self.current:raise ValueError("Cannot rewind clock")
            self.current=stamp
            return self.current
    def tick(self,scheduler):
        return scheduler.tick(now=self())
