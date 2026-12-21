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

    def snapshot(self):
        with self.lock: return {'ready':self.ready,'success_streak':self.good,'failure_streak':self.bad,'successes':self.successes,'failures':self.failures}

    def pending_successes(self):
        with self.lock: return 0 if self.ready else self.successes-self.good

    def pending_failures(self):
        with self.lock: return self.failures-self.bad if self.ready else 0

    def reset(self,*,initial=False):
        if type(initial) is not bool: raise ValueError('Invalid readiness state')
        with self.lock:
            self.ready=initial;self.good=self.bad=0
            return {'ready':self.ready,'success_streak':0,'failure_streak':0}

    def policy(self):
        with self.lock: return {'successes':self.successes,'failures':self.failures}

    def clone(self):
        row=self.snapshot();other=ReadinessHysteresis(successes=row['successes'],failures=row['failures'],initial=row['ready']);other.good=row['success_streak'];other.bad=row['failure_streak']
        return other

    def observe_many(self,reports,*,maximum=1000):
        from itertools import islice
        if type(maximum) is not int or not 1<=maximum<=10000: raise ValueError('Invalid report budget')
        rows=tuple(islice(reports,maximum+1))
        if len(rows)>maximum or any(not isinstance(v,dict) or type(v.get('ready')) is not bool for v in rows): raise ValueError('Invalid reports')
        with self.lock:
            result=[]
            for row in rows:
                prior=self.ready
                if row['ready']:
                    self.good=min(self.good+1,self.successes);self.bad=0
                    if self.good>=self.successes: self.ready=True
                else:
                    self.bad=min(self.bad+1,self.failures);self.good=0
                    if self.bad>=self.failures: self.ready=False
                result.append({'ready':self.ready,'changed':prior!=self.ready,'success_streak':self.good,'failure_streak':self.bad})
            return tuple(result)

    def preview_reports(self,reports,**limits):
        return self.clone().observe_many(reports,**limits)

    def require_ready(self):
        with self.lock:
            if not self.ready: raise RuntimeError('Service not ready')
            return True

    def readiness_report(self):
        row=self.snapshot()
        return {**row,'until_ready':0 if row['ready'] else row['successes']-row['success_streak'],'until_unready':row['failures']-row['failure_streak'] if row['ready'] else 0}
