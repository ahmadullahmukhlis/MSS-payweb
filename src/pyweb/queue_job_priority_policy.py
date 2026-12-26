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

    def below(self,jobs,priority):
        bound=self.resolve(priority)
        return tuple(j for j in self.order(jobs) if self.resolve(j.get('priority'))<bound)

    def between(self,jobs,minimum,maximum):
        a,b=self.resolve(minimum),self.resolve(maximum)
        if a>b: raise ValueError('Reversed priority range')
        return tuple(j for j in self.order(jobs) if a<=self.resolve(j.get('priority'))<=b)

    def priority_counts(self,jobs):
        return {k:len(v) for k,v in self.groups(jobs).items()}

    def highest(self,jobs):
        rows=self.order(jobs)
        return rows[0] if rows else None

    def lowest(self,jobs):
        rows=self.order(jobs)
        if not rows: return None
        value=self.resolve(rows[-1].get('priority'))
        return next(j for j in rows if self.resolve(j.get('priority'))==value)

    def compare(self,left,right):
        a,b=map(self.resolve,(left,right))
        return int(a>b)-int(a<b)

    def partition(self,jobs,threshold):
        bound=self.resolve(threshold);rows=self.order(jobs)
        return {'eligible':tuple(j for j in rows if self.resolve(j.get('priority'))>=bound),'deferred':tuple(j for j in rows if self.resolve(j.get('priority'))<bound)}

    def reprioritize(self,job,value):
        from collections.abc import Mapping
        if not isinstance(job,Mapping): raise TypeError('Expected job mapping')
        return {**job,'priority':self.resolve(value)}

    def bounded_selection(self,jobs,limit,*,minimum=None):
        bound=self.minimum if minimum is None else self.resolve(minimum)
        return self.select(self.at_least(jobs,bound),limit)

    def selection_report(self,jobs,limit):
        rows=self.order(jobs)
        selected=self.select(rows,limit)
        return {'selected':selected,'remaining':rows[len(selected):],'counts':self.priority_counts(selected)}


def priority_aging_plan(policy,jobs,*,seconds_per_step=60,increment=1,limit=100):
    """Rank jobs by effective priority, preserving source order on ties.

    Each job supplies a nonnegative wait_seconds value measured by the caller.
    The returned plan does not mutate jobs or dispatch them.
    """
    from itertools import islice
    from collections.abc import Mapping
    from math import isfinite
    if not isinstance(policy,PriorityPolicy) or type(seconds_per_step) is not int or seconds_per_step<1 or type(increment) is not int or increment<1 or type(limit) is not int or not 0<=limit<=10000:
        raise ValueError("Invalid aging policy")
    rows=tuple(islice(jobs,10001))
    if len(rows)>10000:raise ValueError("Job budget exceeded")
    ranked=[]
    for job in rows:
        if not isinstance(job,Mapping):raise ValueError("Expected job mapping")
        wait=job.get("wait_seconds")
        if type(wait) not in (int,float) or not isfinite(wait) or wait<0:
            raise ValueError("Invalid waiting duration")
        base=policy.resolve(job.get("priority"))
        steps=int(wait//seconds_per_step)
        effective=policy.clamp(base+steps*increment)
        ranked.append({"job":dict(job),"base_priority":base,"effective_priority":effective})
    ranked.sort(key=lambda row:-row["effective_priority"])
    return {"selected":tuple(ranked[:limit]),"deferred":tuple(ranked[limit:])}
