from sqlalchemy import select,func
from .queue import Job
from itertools import islice
def _selection(values,maximum,width):
    if isinstance(values,(str,bytes)):raise ValueError("Expected selection")
    raw=tuple(islice(values,maximum+1))
    if not 1<=len(raw)<=maximum or any(not isinstance(n,str) or not 1<=len(n)<=width for n in raw):raise ValueError("Invalid selection")
    return tuple(dict.fromkeys(raw))
def handler_counts(queue,*,names,states=None,include_zero=False):
    names=_selection(names,100,200)
    if type(include_zero) is not bool:raise ValueError("Invalid zero policy")
    if states is not None:states=_selection(states,20,20)
    if include_zero and states is None:raise ValueError("Explicit states required")
    result={name:dict.fromkeys(states,0) if include_zero else {} for name in names}
    stmt=select(Job.name,Job.state,func.count()).where(Job.name.in_(names))
    if states is not None:stmt=stmt.where(Job.state.in_(states))
    with queue.db.transaction() as s:
        for name,state,count in s.execute(stmt.group_by(Job.name,Job.state)):result[name][state]=count
    return result

def validate_counts(counts):
    if not isinstance(counts,dict) or len(counts)>100 or any(not isinstance(n,str) or not isinstance(states,dict) or any(not isinstance(s,str) or type(c) is not int or c<0 for s,c in states.items()) for n,states in counts.items()):raise ValueError("Invalid handler counts")
    return counts

def handler_totals(counts):
    return {n:sum(states.values()) for n,states in validate_counts(counts).items()}

def state_totals(counts):
    from collections import Counter
    result=Counter()
    for states in validate_counts(counts).values():result.update(states)
    return dict(result)

def state_by_handler(counts,state):
    return {n:states.get(state,0) for n,states in validate_counts(counts).items()}

def idle_handlers(counts):
    return tuple(sorted(n for n,total in handler_totals(counts).items() if total==0))

def handlers_over_threshold(counts,state,threshold):
    if type(threshold) is not int or threshold<0:raise ValueError("Invalid threshold")
    return tuple(sorted(n for n,c in state_by_handler(counts,state).items() if c>threshold))

def largest_backlogs(counts,limit=10):
    if type(limit) is not int or not 1<=limit<=100:raise ValueError("Invalid limit")
    return tuple(sorted(state_by_handler(counts,"pending").items(),key=lambda item:(-item[1],item[0]))[:limit])

def count_changes(previous,current):
    validate_counts(previous);validate_counts(current)
    if previous.keys()!=current.keys():raise ValueError("Handler scopes differ")
    return {n:{s:current[n].get(s,0)-previous[n].get(s,0) for s in sorted(previous[n].keys()|current[n].keys())} for n in previous}

def handler_state_report(queue,*,names):
    counts=handler_counts(queue,names=names)
    return {"counts":counts,"handler_totals":handler_totals(counts),"state_totals":state_totals(counts)}

def require_backlog_limit(counts,maximum):
    if handlers_over_threshold(counts,"pending",maximum):raise RuntimeError("Handler backlog limit exceeded")
    return counts

def handler_state_fraction(counts,state):
    totals=handler_totals(counts)
    return {n:counts[n].get(state,0)/total if total else None for n,total in totals.items()}

def handler_state_distribution(counts,state):
    values=state_by_handler(counts,state); total=sum(values.values())
    return {n:v/total if total else None for n,v in values.items()}

def handler_failure_rates(counts,*,terminal_states=('failed','completed')):
    if not isinstance(terminal_states,(list,tuple)) or "failed" not in terminal_states or len(set(terminal_states))!=len(terminal_states): raise ValueError("Invalid terminal states")
    result={}
    for n,states in validate_counts(counts).items():
        total=sum(states.get(s,0) for s in terminal_states); result[n]=states.get("failed",0)/total if total else None
    return result

def handler_backlog_change(previous,current):
    return {n:states.get("pending",0) for n,states in count_changes(previous,current).items()}

def handler_state_thresholds(counts,thresholds):
    validate_counts(counts)
    if not isinstance(thresholds,dict) or any(n not in counts or not isinstance(v,dict) or any(type(c) is not int or c<0 for c in v.values()) for n,v in thresholds.items()): raise ValueError("Invalid thresholds")
    return tuple((n,s,counts[n].get(s,0),limit) for n,states in thresholds.items() for s,limit in states.items() if counts[n].get(s,0)>limit)

def handler_count_merge(*reports):
    from collections import Counter
    result={}
    for report in reports:
        for name,states in validate_counts(report).items(): result.setdefault(name,Counter()).update(states)
    return validate_counts({n:dict(v) for n,v in result.items()})

def handler_count_select(counts,names,*,states=None):
    counts=validate_counts(counts)
    if not isinstance(names,(list,tuple)) or not set(names)<=counts.keys(): raise ValueError("Invalid handlers")
    return {n:{s:c for s,c in counts[n].items() if states is None or s in states} for n in names}

def handler_state_capacity(counts,capacities,*,state='pending'):
    values=state_by_handler(counts,state)
    if not isinstance(capacities,dict) or capacities.keys()!=values.keys() or any(type(c) is not int or c<0 for c in capacities.values()): raise ValueError("Invalid capacities")
    return {n:{"count":v,"remaining":max(0,capacities[n]-v),"over":max(0,v-capacities[n])} for n,v in values.items()}

def handler_backlog_forecast(counts,throughput):
    values=state_by_handler(counts,"pending")
    if not isinstance(throughput,dict) or throughput.keys()!=values.keys() or any(type(v) not in (int,float) or not __import__("math").isfinite(v) or v<0 for v in throughput.values()): raise ValueError("Invalid throughput")
    return {n:0.0 if not v else v/throughput[n] if throughput[n] else None for n,v in values.items()}

def handler_workload_report(counts,capacities):
    return {"totals":handler_totals(counts),"states":state_totals(counts),"capacity":handler_state_capacity(counts,capacities),"backlog_share":handler_state_distribution(counts,"pending")}
