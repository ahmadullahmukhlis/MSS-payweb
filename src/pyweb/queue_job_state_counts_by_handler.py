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
