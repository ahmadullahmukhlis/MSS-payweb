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
