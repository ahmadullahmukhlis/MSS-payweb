"""Explicit polling and alert transition delivery for an application-owned scheduler."""
from threading import Lock
from pyweb.nightwatch import Policy,evaluate

class Monitor:
    def __init__(self,db,*,notify,policy=Policy(),minutes=15):
        if not callable(notify) or not isinstance(policy,Policy) or type(minutes) is not int or not 1<=minutes<=1440:
            raise ValueError("Invalid monitor configuration")
        self.db,self.notify,self.policy,self.minutes=db,notify,policy,minutes
        self._active=set()
        self._lock=Lock()

    def poll(self,*,now=None):
        if not self._lock.acquire(blocking=False):raise RuntimeError("Monitoring poll already running")
        try:
            report=evaluate(self.db,minutes=self.minutes,policy=self.policy,now=now)
            if not report["sufficient_samples"]:
                return {**report,"notifications":0}
            current=set(report["alerts"])
            count=0
            for name in sorted(current-self._active):
                self.notify({"alert":name,"state":"triggered","samples":report["samples"]})
                self._active.add(name)
                count+=1
            for name in sorted(self._active-current):
                self.notify({"alert":name,"state":"resolved","samples":report["samples"]})
                self._active.remove(name)
                count+=1
            return {**report,"notifications":count}
        finally:self._lock.release()
