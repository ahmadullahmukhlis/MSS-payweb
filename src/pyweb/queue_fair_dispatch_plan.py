from collections import deque
from collections.abc import Mapping

def dispatch_plan(backlogs, *, limit):
    if not isinstance(backlogs,Mapping) or type(limit) is not int or not 0<=limit<=100000:
        raise ValueError("Invalid dispatch configuration")
    if any(not isinstance(name,str) or not name or type(count) is not int or count<0 for name,count in backlogs.items()):
        raise ValueError("Invalid backlog")
    pending=deque((name,count) for name,count in backlogs.items() if count)
    result=[]
    while pending and len(result)<limit:
        name,count=pending.popleft()
        result.append(name)
        if count>1: pending.append((name,count-1))
    return tuple(result)


def validate_backlogs(backlogs):
    if not isinstance(backlogs,Mapping) or len(backlogs)>1000 or any(not isinstance(k,str) or not k or type(v) is not int or v<0 for k,v in backlogs.items()): raise ValueError('Invalid backlog')
    return dict(backlogs)


def weighted_dispatch(backlogs,weights,*,limit):
    rows=validate_backlogs(backlogs)
    if not isinstance(weights,Mapping) or weights.keys()!=rows.keys() or any(type(v) is not int or not 1<=v<=100 for v in weights.values()) or type(limit) is not int or not 0<=limit<=100000: raise ValueError('Invalid dispatch policy')
    pending=deque(k for k,v in rows.items() if v);result=[]
    while pending and len(result)<limit:
        key=pending.popleft();n=min(rows[key],weights[key],limit-len(result));result.extend([key]*n);rows[key]-=n
        if rows[key]: pending.append(key)
    return tuple(result)


def dispatch_counts(plan):
    from collections import Counter
    from itertools import islice
    rows=tuple(islice(plan,100001))
    if len(rows)>100000 or any(not isinstance(v,str) or not v for v in rows): raise ValueError('Invalid plan')
    return dict(Counter(rows))


def remaining_backlogs(backlogs,plan):
    rows=validate_backlogs(backlogs);counts=dispatch_counts(plan)
    if not counts.keys()<=rows.keys() or any(counts[k]>rows[k] for k in counts): raise ValueError('Invalid dispatch plan')
    return {k:v-counts.get(k,0) for k,v in rows.items()}


def capacity_dispatch(backlogs,*,slots,running=0):
    if type(slots) is not int or type(running) is not int or not 0<=running<=slots<=100000: raise ValueError('Invalid capacity')
    return dispatch_plan(validate_backlogs(backlogs),limit=slots-running)


def dispatch_batches(backlogs,*,batch_size,limit):
    if type(batch_size) is not int or not 1<=batch_size<=1000: raise ValueError('Invalid batch size')
    rows=dispatch_plan(validate_backlogs(backlogs),limit=limit)
    return tuple(rows[i:i+batch_size] for i in range(0,len(rows),batch_size))


def dispatch_report(backlogs,plan):
    rows=validate_backlogs(backlogs);counts=dispatch_counts(plan)
    remaining=remaining_backlogs(rows,[k for k,n in counts.items() for _ in range(n)])
    return {'scheduled':sum(counts.values()),'remaining':remaining,'counts':counts}


def restricted_dispatch(backlogs,allowed,*,limit):
    rows=validate_backlogs(backlogs)
    if not isinstance(allowed,(tuple,list,set,frozenset)) or not set(allowed)<=rows.keys(): raise ValueError('Invalid selection')
    return dispatch_plan({k:v for k,v in rows.items() if k in allowed},limit=limit)


def dispatch_with_reservations(backlogs,reservations,*,limit):
    rows=validate_backlogs(backlogs);reserved=validate_backlogs(reservations)
    if not reserved.keys()<=rows.keys() or type(limit) is not int or not 0<=limit<=100000: raise ValueError('Invalid reservations')
    first=[]
    for k,v in reserved.items():
        count=min(v,rows[k],limit-len(first));first.extend([k]*count);rows[k]-=count
    return tuple(first)+dispatch_plan(rows,limit=limit-len(first))


def dispatch_coverage(backlogs,plan):
    rows=validate_backlogs(backlogs);report=dispatch_report(rows,plan);total=sum(rows.values())
    return report['scheduled']/total if total else None

def dispatch_costs(backlogs,costs):
    rows=validate_backlogs(backlogs)
    if not isinstance(costs,Mapping) or costs.keys()!=rows.keys() or any(type(v) is not int or not 1<=v<=100000 for v in costs.values()):raise ValueError('Invalid cost inventory')
    return dict(costs)

def dispatch_limits(backlogs,limits):
    rows=validate_backlogs(backlogs)
    if not isinstance(limits,Mapping) or not limits.keys()<=rows.keys() or any(type(v) is not int or v<0 for v in limits.values()):raise ValueError('Invalid limits')
    return {k:min(v,limits.get(k,v)) for k,v in rows.items()}

def dispatch_cursor_order(backlogs,after=None):
    rows=validate_backlogs(backlogs);keys=tuple(rows)
    if after is None:return keys
    if after not in rows:raise ValueError('Unknown cursor')
    i=keys.index(after)+1
    return keys[i:]+keys[:i]

def cost_dispatch(backlogs,costs,*,budget,limit=1000,after=None,limits=None):
    rows=validate_backlogs(backlogs);costs=dispatch_costs(rows,costs)
    if type(budget) is not int or budget<0 or type(limit) is not int or not 0<=limit<=100000:raise ValueError('Invalid dispatch budget')
    order=dispatch_cursor_order(rows,after);rows=dispatch_limits(rows,limits or {});pending=deque(k for k in order if rows[k]);result=[];spent=0
    while pending and len(result)<limit:
        k=pending.popleft()
        if costs[k]>budget-spent:continue
        result.append(k);spent+=costs[k];rows[k]-=1
        if rows[k]:pending.append(k)
    return {'plan':tuple(result),'spent':spent,'remaining_budget':budget-spent,'cursor':result[-1] if result else after}

def dispatch_plan_cost(plan,costs):
    counts=dispatch_counts(plan)
    if not counts.keys()<=costs.keys() or any(type(v) is not int or v<1 for v in costs.values()):raise ValueError('Invalid costs')
    return sum(n*costs[k] for k,n in counts.items())

def dispatch_require_budget(plan,costs,budget):
    if type(budget) is not int or budget<0:raise ValueError('Invalid budget')
    from itertools import islice
    rows=tuple(islice(plan,100001))
    if dispatch_plan_cost(rows,costs)>budget:raise ValueError('Dispatch cost exceeds budget')
    return rows

def dispatch_cost_batches(plan,costs,*,batch_budget,maximum=1000):
    if type(batch_budget) is not int or batch_budget<1 or type(maximum) is not int or not 1<=maximum<=1000:raise ValueError('Invalid batch policy')
    from itertools import islice
    rows=tuple(islice(plan,100001));dispatch_plan_cost(rows,costs);batches=[];batch=[];spent=0
    for k in rows:
        cost=costs[k]
        if cost>batch_budget:raise ValueError('Job exceeds batch budget')
        if batch and (spent+cost>batch_budget or len(batch)>=maximum):batches.append(tuple(batch));batch=[];spent=0
        batch.append(k);spent+=cost
    if batch:batches.append(tuple(batch))
    return tuple(batches)

def cost_dispatch_report(backlogs,costs,**policy):
    r=cost_dispatch(backlogs,costs,**policy)
    return {**r,**dispatch_report(backlogs,r['plan'])}

def dispatch_resume(backlogs,costs,previous,*,budget,limit=1000):
    remaining=remaining_backlogs(backlogs,previous['plan'])
    return cost_dispatch(remaining,costs,budget=budget,limit=limit,after=previous['cursor'])

def dispatch_affordable_backlogs(backlogs,costs,budget):
    rows=validate_backlogs(backlogs);costs=dispatch_costs(rows,costs)
    if type(budget) is not int or budget<0:raise ValueError('Invalid budget')
    return {k:min(n,budget//costs[k]) for k,n in rows.items()}
