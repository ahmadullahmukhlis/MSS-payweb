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

def duration_task_plan(budget,estimates,*,elapsed=timedelta(0)):
    if not isinstance(budget,DurationBudget) or not isinstance(estimates,dict) or len(estimates)>1000 or any(not isinstance(k,str) or not k for k in estimates):raise ValueError('Invalid task estimates')
    count=budget.admit_prefix(elapsed,estimates.values());keys=tuple(estimates)
    return {'admitted':keys[:count],'deferred':keys[count:],'remaining':budget.remaining(elapsed+sum((estimates[k] for k in keys[:count]),timedelta(0)))}

def duration_task_require(budget,estimates,**options):
    r=duration_task_plan(budget,estimates,**options)
    if r['deferred']:raise TimeoutError('Task plan exceeds budget')
    return r

def duration_clock_value(clock,previous=None):
    from math import isfinite
    if not callable(clock):raise TypeError('Expected clock')
    v=clock()
    if type(v) not in (int,float) or not isfinite(v) or previous is not None and v<previous:raise ValueError('Invalid clock')
    return v

def duration_execute_tasks(budget,estimates,handlers,*,clock):
    from .orm_tools import sync_call
    duration_task_plan(budget,estimates)
    if not isinstance(handlers,dict) or handlers.keys()!=estimates.keys() or any(not callable(v) for v in handlers.values()):raise ValueError('Invalid handlers')
    start=previous=duration_clock_value(clock);results={}
    for key in estimates:
        previous=duration_clock_value(clock,previous);elapsed=timedelta(seconds=previous-start)
        if not budget.allows(elapsed,estimates[key]):break
        results[key]=sync_call(handlers[key])
    end=duration_clock_value(clock,previous);elapsed=timedelta(seconds=end-start)
    return {'results':results,'deferred':tuple(k for k in estimates if k not in results),'elapsed':elapsed,'overrun':budget.overrun(elapsed)}

def duration_execution_require_complete(report):
    if report['deferred'] or report['overrun']>timedelta(0):raise TimeoutError('Task budget exceeded')
    return report['results']

def duration_named_allocations(budget,weights):
    if not isinstance(weights,dict) or not weights:raise ValueError('Invalid weights')
    return dict(zip(weights,budget.split(tuple(weights.values())),strict=True))

def duration_budget_inventory(budgets):
    if not isinstance(budgets,dict) or len(budgets)>1000 or any(not isinstance(k,str) or not k or not isinstance(v,DurationBudget) for k,v in budgets.items()):raise ValueError('Invalid budgets')
    return dict(budgets)

def duration_budget_documents(budgets):
    return {k:v.as_dict() for k,v in duration_budget_inventory(budgets).items()}

def duration_budget_restore(documents):
    if not isinstance(documents,dict) or len(documents)>1000:raise ValueError('Invalid documents')
    return duration_budget_inventory({k:DurationBudget.from_dict(v) for k,v in documents.items()})

def duration_budget_fleet_report(budgets,elapsed):
    rows=duration_budget_inventory(budgets)
    if not isinstance(elapsed,dict) or elapsed.keys()!=rows.keys():raise ValueError('Elapsed inventory mismatch')
    return {k:v.report(elapsed[k]) for k,v in rows.items()}


async def duration_execute_async_tasks(budget,estimates,handlers,*,clock=None,
                                       cancelled=None,on_completed=None):
    """Run tasks in order while estimates fit the remaining admission budget.

    Admitted work is not forcibly interrupted by the budget: callers can
    apply task-specific deadlines where cancellation is safe.
    """
    import asyncio
    from inspect import isawaitable
    if not isinstance(budget,DurationBudget):
        raise ValueError("Invalid duration budget")
    duration_task_plan(budget,estimates)
    if (not isinstance(handlers,dict) or handlers.keys()!=estimates.keys()
            or any(not callable(v) for v in handlers.values())
            or cancelled is not None and not callable(cancelled)
            or on_completed is not None and not callable(on_completed)):
        raise ValueError("Invalid execution policy")
    estimates=dict(estimates)
    handlers=dict(handlers)
    clock=asyncio.get_running_loop().time if clock is None else clock
    start=previous=duration_clock_value(clock)
    results={}
    reason="completed"

    async def invoke(callback,*args):
        result=callback(*args)
        return await result if isawaitable(result) else result

    for key,estimate in estimates.items():
        if cancelled is not None:
            stop=await invoke(cancelled)
            if type(stop) is not bool:
                raise TypeError("Expected boolean cancellation")
            if stop:
                reason="cancelled"
                break
        previous=duration_clock_value(clock,previous)
        elapsed=timedelta(seconds=previous-start)
        if not budget.allows(elapsed,estimate):
            reason="budget"
            break
        results[key]=await invoke(handlers[key])
        if on_completed is not None:
            await invoke(on_completed,key,results[key])
    end=duration_clock_value(clock,previous)
    elapsed=timedelta(seconds=end-start)
    return {"results":results,"deferred":tuple(k for k in estimates if k not in results),
            "elapsed":elapsed,"overrun":budget.overrun(elapsed),"reason":reason}


def duration_priority_plan(budget,estimates,priorities,*,elapsed=timedelta(0)):
    """Greedily admit fitting work by priority, with stable ties and explicit skips.

    Unlike the sequential prefix plan, a large task does not block smaller tasks.
    This is an estimate-based plan, not an execution deadline guarantee.
    """
    if not isinstance(budget,DurationBudget):
        raise ValueError("Invalid budget")
    duration_task_plan(budget,estimates,elapsed=elapsed)
    if not isinstance(priorities,dict) or priorities.keys()!=estimates.keys() or any(type(v) is not int for v in priorities.values()):
        raise ValueError("Invalid priorities")
    remaining=budget.remaining(elapsed)
    selected=[]
    deferred=[]
    for key in sorted(estimates,key=lambda k:-priorities[k]):
        estimate=estimates[key]
        if remaining>timedelta(0) and estimate<=remaining:
            selected.append(key)
            remaining-=estimate
        else:
            deferred.append(key)
    return {"selected":tuple(selected),"deferred":tuple(deferred),"remaining":remaining,
            "allocated":budget.remaining(elapsed)-remaining}
