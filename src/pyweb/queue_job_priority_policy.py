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

    def clamp(self,value):
        if type(value) is not int: raise ValueError('Invalid priority')
        return max(self.minimum,min(self.maximum,value))

    def increase(self,value,amount=1):
        if type(amount) is not int or amount<0: raise ValueError('Invalid increment')
        return self.clamp(self.resolve(value)+amount)

    def decrease(self,value,amount=1):
        if type(amount) is not int or amount<0: raise ValueError('Invalid decrement')
        return self.clamp(self.resolve(value)-amount)

    def normalized(self,value=None):
        v=self.resolve(value)
        return (v-self.minimum)/(self.maximum-self.minimum) if self.maximum>self.minimum else 1.0

    def select(self,jobs,limit):
        if type(limit) is not int or not 0<=limit<=10000: raise ValueError('Invalid job limit')
        return self.order(jobs)[:limit]

    def groups(self,jobs):
        result={}
        for job in self.order(jobs): result.setdefault(self.resolve(job.get('priority')),[]).append(job)
        return {k:tuple(v) for k,v in result.items()}

    def at_least(self,jobs,priority):
        minimum=self.resolve(priority)
        return tuple(job for job in self.order(jobs) if self.resolve(job.get('priority'))>=minimum)

    def with_default(self,value):
        return PriorityPolicy(self.minimum,self.maximum,value)

    def as_dict(self):
        return {'minimum':self.minimum,'maximum':self.maximum,'default':self.default}

    @classmethod
    def from_dict(cls,value):
        if not isinstance(value,dict) or set(value)!={'minimum','maximum','default'}: raise ValueError('Invalid priority document')
        return cls(**value)
