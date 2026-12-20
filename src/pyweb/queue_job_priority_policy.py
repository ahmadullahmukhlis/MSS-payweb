from dataclasses import dataclass
@dataclass(frozen=True)
class PriorityPolicy:
    minimum: int=0
    maximum: int=100
    default: int=50
    def __post_init__(self):
        if any(type(x) is not int for x in (self.minimum,self.maximum,self.default)) or not self.minimum<=self.default<=self.maximum: raise ValueError("Invalid priority policy")
    def resolve(self,value=None):
        if value is None: return self.default
        if type(value) is not int or not self.minimum<=value<=self.maximum: raise ValueError("Invalid priority")
        return value
    def order(self,jobs):
        from itertools import islice
        from collections.abc import Mapping
        rows=tuple(islice(jobs,10001))
        if len(rows)>10000:raise ValueError("Too many jobs")
        if any(not isinstance(job,Mapping) for job in rows):raise TypeError("Expected job mapping")
        return sorted(rows,key=lambda job:-self.resolve(job.get("priority")))
