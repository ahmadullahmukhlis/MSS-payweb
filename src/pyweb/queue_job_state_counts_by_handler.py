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
