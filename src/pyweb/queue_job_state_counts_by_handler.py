from sqlalchemy import select,func
from .queue import Job

def handler_counts(queue,*,names):
    names=tuple(dict.fromkeys(names))
    if not names or len(names)>100 or any(not isinstance(n,str) or not 1<=len(n)<=200 for n in names):raise ValueError("Invalid handler list")
    result={name:{} for name in names}
    with queue.db.transaction() as s:
        statement=select(Job.name,Job.state,func.count()).where(Job.name.in_(names)).group_by(Job.name,Job.state)
        for name,state,count in s.execute(statement):result[name][state]=count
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
