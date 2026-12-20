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

    @classmethod
    def from_datetime(cls,value):
        from datetime import datetime
        if not isinstance(value,datetime) or value.utcoffset() is None or value.microsecond:raise ValueError("Expected aware whole-second datetime")
        return cls(int(value.timestamp()))

    def as_datetime(self):
        from datetime import datetime,timezone
        return datetime.fromtimestamp(self(),timezone.utc)


    def advance_minutes(self,minutes):
        if type(minutes) is not int or minutes<0:raise ValueError("Invalid minutes")
        return self.advance(minutes*60)

    def advance_hours(self,hours):
        if type(hours) is not int or hours<0:raise ValueError("Invalid hours")
        return self.advance(hours*3600)

    def fork(self):
        return ManualClock(self())

    def elapsed_since(self,start):
        now=self()
        if type(start) is not int or not 0<=start<=now:raise ValueError("Invalid start")
        return now-start

    def advance_and_tick(self,scheduler,seconds):
        self.advance(seconds)
        return self.tick(scheduler)

    def tick_sequence(self,scheduler,intervals):
        if not isinstance(intervals,(tuple,list)) or len(intervals)>1000 or any(type(v) is not int or v<0 for v in intervals):raise ValueError("Invalid scenario")
        if self()+sum(intervals)>=2**63:raise ValueError("Clock overflow")
        return tuple(self.advance_and_tick(scheduler,v) for v in intervals)

    def tick_until(self,scheduler,end,step):
        if type(end) is not int or end<self.current or type(step) is not int or step<1 or (end-self.current+step-1)//step>1000:raise ValueError("Invalid tick window")
        results=[]
        while self.current<end:results.append(self.advance_and_tick(scheduler,min(step,end-self.current)))
        return tuple(results)
