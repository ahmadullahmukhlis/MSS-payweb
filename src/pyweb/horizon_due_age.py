"""Current due-job age distribution, not historical time-to-execution."""
import time
from sqlalchemy import select,func,case
from .queue import Queue,Job
from .orm_tools import sync_call


def due_age_histogram(queue,actor,names,authorize,*,boundaries=(30,60,300,900,3600),now=None,claimable_only=False,percentiles=None):
    if percentiles is not None and (not isinstance(percentiles,(list,tuple)) or not 1<=len(percentiles)<=10 or any(type(p) is not int or not 1<=p<=100 for p in percentiles) or len(set(percentiles))!=len(percentiles)):raise ValueError('Invalid percentile selection')
    if type(claimable_only) is not bool:raise ValueError("Invalid lease filter")
    if not isinstance(queue,Queue) or not callable(authorize):
        raise TypeError("Queue and policy required")
    if (not isinstance(names,(list,tuple)) or not 1<=len(names)<=100
            or any(not isinstance(n,str) or not queue.registered(n) for n in names)
            or len(set(names))!=len(names)):
        raise ValueError("Invalid job selection")
    if (not isinstance(boundaries,(list,tuple)) or not 1<=len(boundaries)<=20
            or any(type(v) is not int or not 0<=v<=31536000 for v in boundaries)
            or any(a>=b for a,b in zip(boundaries,boundaries[1:]))):
        raise ValueError("Invalid age boundaries")
    if actor is None or any(sync_call(authorize,actor,name) is not True for name in names):
        raise PermissionError("Queue age report denied")
    stamp=int(time.time()) if now is None else now
    if type(stamp) is not int or not 0<=stamp<2**63:
        raise ValueError("Invalid report time")
    age=stamp-Job.available
    bucket=case(*[(age<=value,i) for i,value in enumerate(boundaries)],else_=len(boundaries))
    criteria=(Job.name.in_(names),Job.state=="pending",Job.available<=stamp)
    if claimable_only:
        from sqlalchemy import or_
        criteria+= (or_(Job.lease_until.is_(None),Job.lease_until<=stamp),)
    with queue.db.transaction() as session:
        rows=session.execute(select(Job.name,bucket.label("bucket"),func.count(),func.max(age))
                             .where(*criteria).group_by(Job.name,bucket)).all()
    counts={n:[0]*(len(boundaries)+1) for n in names}
    oldest=dict.fromkeys(names)
    for name,index,count,maximum in rows:
        counts[name][index]=int(count)
        oldest[name]=max(oldest[name] or 0,int(maximum))
    totals=[sum(counts[name][i] for name in names) for i in range(len(boundaries)+1)]
    result={"as_of":stamp,"upper_bounds_seconds":[*boundaries,None],
            "jobs":[{"name":name,"buckets":counts[name],"due":sum(counts[name]),
                     "oldest_due_seconds":oldest[name]} for name in names],
            "totals":totals,"due":sum(totals),
            "oldest_due_seconds":max((v for v in oldest.values() if v is not None),default=None)}
    if percentiles is not None:
        def bounds(values):
            total=sum(values);output={}
            for p in percentiles:
                threshold=(total*p+99)//100;running=0;upper=None
                if total:
                    for index,count in enumerate(values):
                        running+=count
                        if running>=threshold:
                            upper=boundaries[index] if index<len(boundaries) else None;break
                output[str(p)]=upper
            return output
        result['percentile_upper_bounds']=bounds(totals)
        for row in result['jobs']:row['percentile_upper_bounds']=bounds(row['buckets'])
    return result
