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
