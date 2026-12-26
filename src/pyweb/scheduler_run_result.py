from dataclasses import dataclass
from datetime import datetime,timezone
@dataclass(frozen=True)
class RunResult:
    started: datetime
    finished: datetime
    outcome: str
    def __post_init__(self):
        if any(v.utcoffset() is None for v in (self.started,self.finished)): raise ValueError("Timezone required")
        if self.finished.astimezone(timezone.utc)<self.started.astimezone(timezone.utc) or self.outcome not in ("success","failure","cancelled"): raise ValueError("Invalid result")
    @property
    def elapsed_seconds(self):
        return (self.finished.astimezone(timezone.utc)-self.started.astimezone(timezone.utc)).total_seconds()
    @property
    def succeeded(self): return self.outcome=="success"
    def as_dict(self):
        return {"outcome":self.outcome,"elapsed_seconds":self.elapsed_seconds,"started":self.started.astimezone(timezone.utc).isoformat(),"finished":self.finished.astimezone(timezone.utc).isoformat()}

    @classmethod
    def from_dict(cls,document):
        if not isinstance(document,dict) or set(document)!={"outcome","elapsed_seconds","started","finished"}:raise ValueError("Invalid run document")
        if any(not isinstance(document[key],str) or len(document[key])>64 for key in ("started","finished")):raise ValueError("Invalid timestamps")
        result=cls(datetime.fromisoformat(document["started"]),datetime.fromisoformat(document["finished"]),document["outcome"])
        elapsed=document["elapsed_seconds"]
        if type(elapsed) not in (int,float) or elapsed!=result.elapsed_seconds:raise ValueError("Inconsistent duration")
        return result

    def failed(self):
        return self.outcome=='failure'

    def cancelled(self):
        return self.outcome=='cancelled'

    def duration_ms(self):
        return self.elapsed_seconds*1000

    def within_budget(self,seconds):
        if seconds<0: raise ValueError('negative budget')
        return self.elapsed_seconds<=seconds

    def overrun_seconds(self,budget):
        if budget<0: raise ValueError('negative budget')
        return max(0,self.elapsed_seconds-budget)

    def overlaps(self,other):
        return max(self.started,other.started)<min(self.finished,other.finished)

    def with_outcome(self,outcome):
        from dataclasses import replace
        return replace(self,outcome=outcome)

    def to_json(self):
        import json
        return json.dumps(self.as_dict(),sort_keys=True)

    @classmethod
    def from_json(cls,raw):
        import json
        return cls.from_dict(json.loads(raw))

    def gap_seconds(self,other):
        return max(0,(other.started-self.finished).total_seconds(),(self.started-other.finished).total_seconds())

def run_result_inventory(results,*,maximum=1000):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=10000: raise ValueError('Invalid result budget')
    rows=tuple(islice(results,maximum+1))
    if len(rows)>maximum or any(not isinstance(r,RunResult) for r in rows): raise ValueError('Invalid run inventory')
    return rows

def run_outcome_counts(results):
    from collections import Counter
    counts=Counter(r.outcome for r in run_result_inventory(results))
    return {k:counts[k] for k in ('success','failure','cancelled')}

def run_total_seconds(results):
    return sum(r.elapsed_seconds for r in run_result_inventory(results))

def run_average_seconds(results):
    rows=run_result_inventory(results)
    return run_total_seconds(rows)/len(rows) if rows else None

def run_select_outcome(results,outcome):
    if outcome not in ('success','failure','cancelled'): raise ValueError('Invalid outcome')
    return tuple(r for r in run_result_inventory(results) if r.outcome==outcome)

def run_longest(results):
    return max(run_result_inventory(results),key=lambda r:r.elapsed_seconds,default=None)

def run_over_budget(results,budget):
    import math
    if type(budget) not in (int,float) or not math.isfinite(budget) or budget<0: raise ValueError('Invalid duration budget')
    return tuple(r for r in run_result_inventory(results) if not r.within_budget(budget))

def run_overlap_pairs(results):
    rows=run_result_inventory(results,maximum=1000)
    return tuple((i,j) for i,a in enumerate(rows) for j,b in enumerate(rows[i+1:],i+1) if max(a.started.astimezone(timezone.utc),b.started.astimezone(timezone.utc))<min(a.finished.astimezone(timezone.utc),b.finished.astimezone(timezone.utc)))

def run_success_ratio(results):
    from fractions import Fraction
    rows=run_result_inventory(results)
    return Fraction(sum(r.succeeded for r in rows),len(rows)) if rows else None

def run_summary(results):
    rows=run_result_inventory(results)
    return {'total':len(rows),'outcomes':run_outcome_counts(rows),'total_seconds':run_total_seconds(rows),'average_seconds':run_average_seconds(rows),'success_ratio':float(run_success_ratio(rows)) if rows else None}


def run_concurrency_report(results):
    """Sweep UTC boundaries with half-open run intervals and no double counting."""
    rows=run_result_inventory(results,maximum=1000)
    points={}
    for row in rows:
        start=row.started.astimezone(timezone.utc)
        end=row.finished.astimezone(timezone.utc)
        if start==end:continue
        points[start]=points.get(start,0)+1
        points[end]=points.get(end,0)-1
    active=peak=0
    busy=overlap=0.0
    previous=None
    for instant,delta in sorted(points.items()):
        if previous is not None:
            duration=(instant-previous).total_seconds()
            if active:busy+=duration
            if active>1:overlap+=duration
        active+=delta
        peak=max(peak,active)
        previous=instant
    return {"runs":len(rows),"peak":peak,"busy_seconds":busy,
            "overlap_seconds":overlap,"work_seconds":sum(r.elapsed_seconds for r in rows)}
