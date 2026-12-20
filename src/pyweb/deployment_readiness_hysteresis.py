"""Debounce readiness changes from an existing aggregate probe report."""
from threading import Lock
class ReadinessHysteresis:
    def __init__(self,*,successes=2,failures=2,initial=False):
        if any(type(v) is not int or not 1<=v<=1000 for v in (successes,failures)) or type(initial) is not bool: raise ValueError("Invalid readiness policy")
        self.successes=successes;self.failures=failures;self.ready=initial
        self.good=self.bad=0;self.lock=Lock()
    def observe(self,report):
        if not isinstance(report,dict) or type(report.get("ready")) is not bool: raise ValueError("Invalid readiness report")
        with self.lock:
            prior=self.ready
            if report["ready"]:
                self.good=min(self.good+1,self.successes);self.bad=0
                if self.good>=self.successes: self.ready=True
            else:
                self.bad=min(self.bad+1,self.failures);self.good=0
                if self.bad>=self.failures: self.ready=False
            return {"ready":self.ready,"changed":prior!=self.ready,"success_streak":self.good,"failure_streak":self.bad}
