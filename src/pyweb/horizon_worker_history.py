"""Per-worker aggregate queue attempt telemetry without payload disclosure."""
import re,time
from sqlalchemy import select,func
from .queue_history import QueueAttempt
from .orm_tools import sync_call

def worker_history(db, actor, worker, authorize, *, minutes=60, now=None):
    if not isinstance(worker,str) or not re.fullmatch(r"[a-f0-9]{32}",worker):
        raise ValueError("Invalid worker")
    if type(minutes) is not int or not 1<=minutes<=1440:
        raise ValueError("Invalid history window")
    if not callable(authorize) or actor is None or sync_call(authorize,actor,worker) is not True:
        raise PermissionError("Worker history denied")
    stamp=int(time.time()) if now is None else now
    if type(stamp) is not int or not 0<=stamp<2**63:raise ValueError("Invalid time")
    end=stamp//60
    with db.transaction() as s:
        rows=s.execute(select(QueueAttempt.outcome,func.count(),func.sum(QueueAttempt.runtime_ms))
            .where(QueueAttempt.worker==worker,QueueAttempt.minute.between(end-minutes+1,end),
                   QueueAttempt.outcome.in_(("done","failed","retried")))
            .group_by(QueueAttempt.outcome)).all()
    counts={key:0 for key in ("done","failed","retried")}
    runtime=0
    for outcome,count,total in rows:
        counts[outcome]=count;runtime+=int(total or 0)
    attempts=sum(counts.values())
    return {"worker":worker,"minutes":minutes,"attempts":attempts,"counts":counts,
            "average_runtime_ms":round(runtime/attempts,2) if attempts else None}

def history_validate(row):
    import math
    if not isinstance(row,dict) or not isinstance(row.get('worker'),str) or not re.fullmatch(r'[a-f0-9]{32}',row['worker']) or type(row.get('minutes')) is not int or not 1<=row['minutes']<=1440:raise ValueError('Invalid history')
    counts=row.get('counts')
    if not isinstance(counts,dict) or set(counts)!={'done','failed','retried'} or any(type(v) is not int or not 0<=v<2**63 for v in counts.values()) or type(row.get('attempts')) is not int or row['attempts']!=sum(counts.values()):raise ValueError('Invalid counts')
    a=row.get('average_runtime_ms')
    if (a is None)!=(row['attempts']==0) or a is not None and (type(a) not in (int,float) or not math.isfinite(a) or a<0):raise ValueError('Invalid runtime')
    return row

def history_outcome_rates(row):
    row=history_validate(row);n=row['attempts']
    return {k:v/n if n else 0.0 for k,v in row['counts'].items()}

def history_throughput(row):
    row=history_validate(row)
    return row['attempts']/row['minutes']

def history_require_success(row,*,minimum_rate=.95,minimum_attempts=1):
    import math
    if type(minimum_rate) not in (int,float) or not math.isfinite(minimum_rate) or not 0<=minimum_rate<=1 or type(minimum_attempts) is not int or minimum_attempts<1:raise ValueError('Invalid success policy')
    row=history_validate(row)
    if row['attempts']<minimum_attempts or history_outcome_rates(row)['done']<minimum_rate:raise RuntimeError('Worker success gate failed')
    return row

def history_require_runtime(row,maximum_ms):
    import math
    if type(maximum_ms) not in (int,float) or not math.isfinite(maximum_ms) or maximum_ms<0:raise ValueError('Invalid runtime budget')
    row=history_validate(row)
    if row['average_runtime_ms'] is None or row['average_runtime_ms']>maximum_ms:raise RuntimeError('Runtime gate failed')
    return row

def history_compare(before,after):
    a,b=history_validate(before),history_validate(after)
    if a['worker']!=b['worker'] or a['minutes']!=b['minutes']:raise ValueError('Incompatible history windows')
    return {'attempts':b['attempts']-a['attempts'],'counts':{k:b['counts'][k]-a['counts'][k] for k in a['counts']},'success_rate':history_outcome_rates(b)['done']-history_outcome_rates(a)['done']}

def history_fleet_summary(rows):
    if not isinstance(rows,(list,tuple)) or not 1<=len(rows)<=100:raise ValueError('Invalid worker history batch')
    rows=[history_validate(r) for r in rows]
    if len({r['worker'] for r in rows})!=len(rows) or len({r['minutes'] for r in rows})!=1:raise ValueError('Incompatible history batch')
    counts={k:sum(r['counts'][k] for r in rows) for k in ('done','failed','retried')};n=sum(counts.values())
    return {'workers':len(rows),'attempts':n,'counts':counts,'average_runtime_ms':sum((r['average_runtime_ms'] or 0)*r['attempts'] for r in rows)/n if n else None}

def history_worker_rank(rows,*,limit=10,metric='done'):
    history_fleet_summary(rows)
    if type(limit) is not int or not 1<=limit<=100:raise ValueError('Invalid rank limit')
    if metric not in ('done','failed','retried','attempts','success_rate','runtime'):raise ValueError('Invalid ranking metric')
    def score(row):
        if metric in row['counts']:return row['counts'][metric]
        if metric=='attempts':return row['attempts']
        if metric=='success_rate':return history_outcome_rates(row)['done']
        return row['average_runtime_ms'] if row['average_runtime_ms'] is not None else -1
    return tuple(r['worker'] for r in sorted(rows,key=lambda r:(-score(r),r['worker']))[:limit])

def history_batch(db,actor,workers,authorize,*,minutes=60,now=None):
    if not isinstance(workers,(list,tuple)) or not 1<=len(workers)<=100 or any(not isinstance(w,str) or not re.fullmatch(r"[a-f0-9]{32}",w) for w in workers) or len(set(workers))!=len(workers):
        raise ValueError("Invalid workers")
    workers=tuple(workers)
    if type(minutes) is not int or not 1<=minutes<=1440:
        raise ValueError("Invalid history window")
    stamp=int(time.time()) if now is None else now
    if type(stamp) is not int or not 0<=stamp<2**63:
        raise ValueError("Invalid time")
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,w) is not True for w in workers):
        raise PermissionError("Worker history denied")
    end=stamp//60
    result={w:{"worker":w,"minutes":minutes,"attempts":0,
               "counts":dict.fromkeys(("done","failed","retried"),0),"average_runtime_ms":None} for w in workers}
    runtimes=dict.fromkeys(workers,0)
    with db.transaction() as s:
        rows=s.execute(select(QueueAttempt.worker,QueueAttempt.outcome,func.count(),func.sum(QueueAttempt.runtime_ms))
            .where(QueueAttempt.worker.in_(workers),QueueAttempt.minute.between(end-minutes+1,end),
                   QueueAttempt.outcome.in_(("done","failed","retried")))
            .group_by(QueueAttempt.worker,QueueAttempt.outcome))
        for worker,outcome,count,total in rows:
            result[worker]["counts"][outcome]=count
            result[worker]["attempts"]+=count
            runtimes[worker]+=int(total or 0)
    for worker,row in result.items():
        if row["attempts"]:
            row["average_runtime_ms"]=round(runtimes[worker]/row["attempts"],2)
    return tuple(result.values())

def history_fleet_alerts(db,actor,workers,authorize,*,policies,minutes=60,now=None):
    from .horizon_alerts import AlertPolicy,checked_alerts
    if not isinstance(workers,(list,tuple)) or any(not isinstance(w,str) for w in workers):
        raise ValueError("Invalid workers")
    if not isinstance(policies,dict) or set(policies)!=set(workers) or any(not isinstance(p,AlertPolicy) for p in policies.values()):
        raise ValueError("Invalid alert policies")
    policies=dict(policies)
    rows=history_batch(db,actor,workers,authorize,minutes=minutes,now=now)
    result={}
    for row in rows:
        worker=row["worker"]
        alert=checked_alerts({"points":[row["counts"]],"average_runtime_ms":row["average_runtime_ms"]},policies[worker])
        result[worker]={**row,**alert}
    return {"workers":result,"unhealthy":tuple(w for w,v in result.items() if v["alerts"]),
            "insufficient_samples":tuple(w for w,v in result.items() if not v["sufficient_samples"])}

def inspect_fleet_history(db,actor,workers,authorize,**options):
    return history_fleet_summary(history_batch(db,actor,workers,authorize,**options))


def history_fleet_readiness(rows,*,minimum_rate=.95,minimum_attempts=1,maximum_ms=30000):
    """Distinguish insufficient observations from actual worker policy failures."""
    import math
    if type(minimum_rate) not in (int,float) or not math.isfinite(minimum_rate) or not 0<=minimum_rate<=1 or type(minimum_attempts) is not int or minimum_attempts<1 or type(maximum_ms) not in (int,float) or not math.isfinite(maximum_ms) or maximum_ms<0:
        raise ValueError("Invalid readiness policy")
    summary=history_fleet_summary(rows)
    failed={}
    insufficient=[]
    for row in rows:
        key=row["worker"]
        if row["attempts"]<minimum_attempts:
            insufficient.append(key)
            continue
        reasons=[]
        if history_outcome_rates(row)["done"]<minimum_rate:reasons.append("success_rate")
        if row["average_runtime_ms"]>maximum_ms:reasons.append("runtime")
        if reasons:failed[key]=tuple(reasons)
    return {**summary,"ready":not failed and not insufficient,"failed":failed,"insufficient":tuple(insufficient)}
