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
        return sorted(jobs,key=lambda job:-self.resolve(job.get("priority")))
