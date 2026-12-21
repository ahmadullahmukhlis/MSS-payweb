from dataclasses import dataclass
from datetime import timedelta

@dataclass(frozen=True)
class DurationBudget:
    maximum: timedelta
    def __post_init__(self):
        if not isinstance(self.maximum,timedelta) or self.maximum<=timedelta(0):
            raise ValueError("Invalid duration budget")
    def remaining(self,elapsed):
        if not isinstance(elapsed,timedelta) or elapsed<timedelta(0):
            raise ValueError("Invalid elapsed duration")
        return max(timedelta(0),self.maximum-elapsed)
    def exhausted(self,elapsed):
        return self.remaining(elapsed)==timedelta(0)
    def allows(self,elapsed,estimate):
        if not isinstance(estimate,timedelta) or estimate<timedelta(0):
            raise ValueError("Invalid estimate")
        return not self.exhausted(elapsed) and estimate<=self.remaining(elapsed)

    def deadline(self,started):
        from datetime import datetime,timezone
        if not isinstance(started,datetime) or started.utcoffset() is None:raise ValueError("Aware start required")
        return started.astimezone(timezone.utc)+self.maximum

    def remaining_at(self,started,now):
        from datetime import datetime,timezone
        deadline=self.deadline(started)
        if not isinstance(now,datetime) or now.utcoffset() is None:raise ValueError("Aware instant required")
        instant=now.astimezone(timezone.utc)
        if instant<started.astimezone(timezone.utc):raise ValueError("Instant precedes start")
        return max(timedelta(0),deadline-instant)

    def consume(self,elapsed):
        remaining=self.remaining(elapsed)
        if not remaining: raise TimeoutError('Duration budget exhausted')
        return DurationBudget(remaining)

    def require(self,elapsed,estimate):
        if not self.allows(elapsed,estimate): raise TimeoutError('Insufficient duration budget')
        return self.remaining(elapsed)

    def used_fraction(self,elapsed):
        self.remaining(elapsed)
        return min(1,elapsed/self.maximum)

    def overrun(self,elapsed):
        self.remaining(elapsed)
        return max(timedelta(0),elapsed-self.maximum)

    def fits_sequence(self,elapsed,estimates):
        from itertools import islice
        rows=tuple(islice(estimates,1001))
        if len(rows)>1000 or any(not isinstance(v,timedelta) or v<timedelta(0) for v in rows): raise ValueError('Invalid estimates')
        return self.allows(elapsed,sum(rows,timedelta(0)))

    def split(self,weights):
        if not isinstance(weights,(tuple,list)) or not 1<=len(weights)<=1000 or any(type(v) is not int or v<1 for v in weights): raise ValueError('Invalid weights')
        from .money_allocation import allocate_minor
        parts=allocate_minor(self.maximum//timedelta(microseconds=1),weights)
        if not all(parts): raise ValueError('Budget too small')
        return tuple(DurationBudget(timedelta(microseconds=v)) for v in parts)

    def with_limit(self,limit):
        return DurationBudget(min(self.maximum,DurationBudget(limit).maximum))

    def require_at(self,started,now,estimate):
        if not isinstance(estimate,timedelta) or estimate<timedelta(0): raise ValueError('Invalid estimate')
        remaining=self.remaining_at(started,now)
        if remaining<=timedelta(0) or estimate>remaining: raise TimeoutError('Insufficient duration budget')
        return remaining

    def as_dict(self):
        return {'maximum_us':self.maximum//timedelta(microseconds=1)}

    @classmethod
    def from_dict(cls,value):
        if not isinstance(value,dict) or set(value)!={'maximum_us'} or type(value['maximum_us']) is not int or not 1<=value['maximum_us']<=10**18: raise ValueError('Invalid duration document')
        return cls(timedelta(microseconds=value['maximum_us']))

    def remaining_fraction(self,elapsed):
        return self.remaining(elapsed)/self.maximum

    def report(self,elapsed):
        return {'remaining':self.remaining(elapsed),'exhausted':self.exhausted(elapsed),'overrun':self.overrun(elapsed)}

    def allows_at(self,started,now,estimate):
        if not isinstance(estimate,timedelta) or estimate<timedelta(0): raise ValueError('Invalid estimate')
        remaining=self.remaining_at(started,now)
        return remaining>timedelta(0) and estimate<=remaining

    def extend(self,extra):
        if not isinstance(extra,timedelta) or extra<timedelta(0): raise ValueError('Invalid extension')
        return DurationBudget(self.maximum+extra)

    def reserve(self,elapsed,reserved):
        remaining=self.require(elapsed,reserved)-reserved
        if remaining<=timedelta(0): raise TimeoutError('No unreserved duration')
        return DurationBudget(remaining)

    def admit_prefix(self,elapsed,estimates):
        from itertools import islice
        rows=tuple(islice(estimates,1001))
        if len(rows)>1000 or any(not isinstance(v,timedelta) or v<timedelta(0) for v in rows): raise ValueError('Invalid estimates')
        remaining=self.remaining(elapsed);count=0
        for estimate in rows:
            if remaining<=timedelta(0) or estimate>remaining: break
            count+=1;remaining-=estimate
        return count

    def sequence_report(self,elapsed,estimates):
        from itertools import islice
        rows=tuple(islice(estimates,1001));count=self.admit_prefix(elapsed,rows)
        return {'admitted':rows[:count],'deferred':rows[count:],'remaining':self.remaining(elapsed+sum(rows[:count],timedelta(0)))}

    def overrun_at(self,started,now):
        from datetime import timezone
        self.remaining_at(started,now)
        return max(timedelta(0),now.astimezone(timezone.utc)-self.deadline(started))

    def exhausted_at(self,started,now):
        return self.remaining_at(started,now)==timedelta(0)

    def require_sequence(self,elapsed,estimates):
        from itertools import islice
        rows=tuple(islice(estimates,1001))
        if not self.fits_sequence(elapsed,rows): raise TimeoutError('Sequence exceeds duration budget')
        return self.remaining(elapsed+sum(rows,timedelta(0)))
