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
