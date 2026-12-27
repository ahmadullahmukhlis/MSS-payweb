"""Inspect selected worker registrations without revealing unrelated fleet data."""
import time,re
from sqlalchemy import select
from .queue_supervision import Worker
from .orm_tools import sync_call
def worker_selection(db,actor,identities,authorize,*,now=None):
    if not callable(authorize):raise TypeError("Explicit worker policy required")
    if not isinstance(identities,(list,tuple)) or not 1<=len(identities)<=100 or any(not isinstance(i,str) or not re.fullmatch(r"[a-f0-9]{32}",i) for i in identities) or len(set(identities))!=len(identities):
        raise ValueError("Invalid worker selection")
    if actor is None or any(sync_call(authorize,actor,i) is not True for i in identities):raise PermissionError("Worker selection denied")
    stamp=int(time.time()) if now is None else now
    if type(stamp) is not int or not 0<=stamp<2**63:raise ValueError("Invalid time")
    with db.transaction() as s:
        rows=s.execute(select(Worker.id,Worker.state,Worker.paused,Worker.seen,Worker.expires)
                       .where(Worker.id.in_(identities))).all()
    result={identity:{"id":identity,"state":"stale" if state!="stopped" and expires<=stamp else state,
                      "pause_requested":paused,"last_seen":seen,"expires":expires}
            for identity,state,paused,seen,expires in rows}
    return {"workers":[result[i] for i in identities if i in result],"missing":[i for i in identities if i not in result]}

def selection_validate(report):
    if not isinstance(report,dict) or set(report)!={'workers','missing'} or not isinstance(report['workers'],list) or not isinstance(report['missing'],list) or len(report['workers'])+len(report['missing'])>100:raise ValueError('Invalid worker report')
    ids=[]
    for row in report['workers']:
        if not isinstance(row,dict) or set(row)!={'id','state','pause_requested','last_seen','expires'} or row.get('state') not in ('idle','busy','running','paused','stale','stopped') or type(row.get('pause_requested')) is not bool or any(type(row.get(k)) is not int or not 0<=row[k]<2**63 for k in ('last_seen','expires')):raise ValueError('Invalid worker row')
        ids.append(row.get('id'))
    ids+=report['missing']
    if any(not isinstance(i,str) or not re.fullmatch(r'[a-f0-9]{32}',i) for i in ids) or len(set(ids))!=len(ids):raise ValueError('Invalid worker identities')
    return report

def selection_counts(report):
    from collections import Counter
    rows=selection_validate(report)
    return dict(Counter(r['state'] for r in rows['workers']))

def selection_available(report):
    return tuple(r['id'] for r in selection_validate(report)['workers'] if r['state']=='idle' and not r['pause_requested'])

def selection_paused(report):
    return tuple(r['id'] for r in selection_validate(report)['workers'] if r['pause_requested'] or r['state']=='paused')

def selection_require_complete(report):
    rows=selection_validate(report)
    if rows['missing']:raise LookupError('Selected workers unavailable')
    return tuple(dict(r) for r in rows['workers'])

def selection_require_capacity(report,minimum):
    if type(minimum) is not int or not 0<=minimum<=100:raise ValueError('Invalid capacity')
    workers=selection_available(report)
    if len(workers)<minimum:raise RuntimeError('Insufficient worker capacity')
    return workers

def selection_heartbeat_ages(report,*,now):
    if type(now) is not int or not 0<=now<2**63:raise ValueError('Invalid time')
    return {r['id']:max(0,now-r['last_seen']) for r in selection_validate(report)['workers']}

def selection_expiring(report,*,now,within=30):
    if type(now) is not int or not 0<=now<2**63 or type(within) is not int or not 0<=within<=86400:raise ValueError('Invalid time')
    return tuple(r['id'] for r in selection_validate(report)['workers'] if r['state'] not in ('stopped','stale') and now<r['expires']<=now+within)

def selection_report(report):
    rows=selection_validate(report)
    return {'selected':len(rows['workers'])+len(rows['missing']),'found':len(rows['workers']),'missing':len(rows['missing']),'available':len(selection_available(rows)),'states':selection_counts(rows)}

def inspect_selection_capacity(db,actor,identities,authorize,*,minimum,now=None):
    report=worker_selection(db,actor,identities,authorize,now=now)
    selection_require_complete(report);selection_require_capacity(report,minimum)
    return selection_report(report)


def selection_admission(report,*,now,minimum=1,minimum_lease=5,maximum_heartbeat_age=30):
    """Classify selected workers for admission without claiming job leases."""
    if (type(now) is not int or not 0<=now<2**63
            or type(minimum) is not int or not 0<=minimum<=100
            or type(minimum_lease) is not int or not 1<=minimum_lease<=3600
            or type(maximum_heartbeat_age) is not int or not 0<=maximum_heartbeat_age<=3600):
        raise ValueError("Invalid worker admission policy")
    rows=selection_validate(report)
    eligible=[]; excluded={}
    for row in rows["workers"]:
        identity=row["id"]
        if row["state"]!="idle":reason="not_idle"
        elif row["pause_requested"]:reason="pause_requested"
        elif row["last_seen"]>now:reason="future_heartbeat"
        elif row["expires"]<=now:reason="expired"
        elif row["expires"]-now<minimum_lease:reason="short_lease"
        elif now-row["last_seen"]>maximum_heartbeat_age:reason="old_heartbeat"
        else:
            eligible.append(identity)
            continue
        excluded[identity]=reason
    excluded.update((identity,"missing") for identity in rows["missing"])
    return {"ready":len(eligible)>=minimum,"eligible":tuple(eligible),"excluded":excluded,
            "required":minimum,"shortfall":max(0,minimum-len(eligible))}

def inspect_worker_admission(db,actor,identities,authorize,*,now=None,**policy):
    stamp=int(time.time()) if now is None else now
    report=worker_selection(db,actor,identities,authorize,now=stamp)
    return selection_admission(report,now=stamp,**policy)


def selection_ranked_admission(report,*,now,limit=10,**policy):
    """Rank eligible idle workers; does not claim or reserve any worker."""
    if type(limit) is not int or not 1<=limit<=100:
        raise ValueError("Invalid selection limit")
    result=selection_admission(report,now=now,**policy)
    rows={row["id"]:row for row in selection_validate(report)["workers"]}
    ranked=tuple(sorted(result["eligible"],key=lambda key:(-rows[key]["last_seen"],-rows[key]["expires"],key)))
    return {**result,"selected":ranked[:limit],"deferred":ranked[limit:],
            "ready":len(ranked[:limit])>=result["required"],
            "shortfall":max(0,result["required"]-len(ranked[:limit]))}

def selection_health(report,*,now,within=30):
    rows=selection_validate(report)
    ages=selection_heartbeat_ages(rows,now=now)
    expiring=selection_expiring(rows,now=now,within=within)
    return {'ages':ages,'expiring':expiring,'future_heartbeats':tuple(r['id'] for r in rows['workers'] if r['last_seen']>now),'missing':tuple(rows['missing']),'available':selection_available(rows)}
