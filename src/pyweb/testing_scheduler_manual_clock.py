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

    def advance_days(self,days):
        if type(days) is not int or days<0: raise ValueError('invalid days')
        return self.advance(days*86400)

    def deadline(self,seconds):
        if type(seconds) is not int or seconds<0 or self()+seconds>=2**63: raise ValueError('invalid deadline')
        return self()+seconds

    def remaining_until(self,deadline):
        if type(deadline) is not int or not 0<=deadline<2**63: raise ValueError('invalid deadline')
        return max(0,deadline-self())

    def expired(self,deadline):
        return self.remaining_until(deadline)==0

    def advance_to_datetime(self,value):
        return self.advance_to(type(self).from_datetime(value)())

    def advance_to_next_minute(self):
        return self.advance_to((self()//60+1)*60)

    def advance_to_next_hour(self):
        return self.advance_to((self()//3600+1)*3600)

    def tick_at(self,scheduler,timestamp):
        self.advance_to(timestamp)
        return self.tick(scheduler)

    def tick_many_at(self,scheduler,timestamps):
        values=list(timestamps)
        if any(type(v) is not int or not 0<=v<2**63 for v in values) or values!=sorted(values) or (values and values[0]<self()): raise ValueError('invalid timestamps')
        return [self.tick_at(scheduler,v) for v in values]

    def seconds_since_epoch(self):
        return self()
