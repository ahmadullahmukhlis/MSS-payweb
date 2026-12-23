"""Inspect selected worker registrations without revealing unrelated fleet data."""
import time,re
from sqlalchemy import select
from .queue_supervision import Worker
def worker_selection(db,actor,identities,authorize,*,now=None):
    if not callable(authorize):raise TypeError("Explicit worker policy required")
    if not isinstance(identities,(list,tuple)) or not 1<=len(identities)<=100 or any(not isinstance(i,str) or not re.fullmatch(r"[a-f0-9]{32}",i) for i in identities) or len(set(identities))!=len(identities):
        raise ValueError("Invalid worker selection")
    if actor is None or any(authorize(actor,i) is not True for i in identities):raise PermissionError("Worker selection denied")
    stamp=int(time.time()) if now is None else now
    if type(stamp) is not int or stamp<0:raise ValueError("Invalid time")
    with db.transaction() as s:
        rows=list(s.scalars(select(Worker).where(Worker.id.in_(identities))))
        result={r.id:{"id":r.id,"state":"stale" if r.state!="stopped" and r.expires<=stamp else r.state,"pause_requested":r.paused,"last_seen":r.seen,"expires":r.expires} for r in rows}
    return {"workers":[result[i] for i in identities if i in result],"missing":[i for i in identities if i not in result]}

def selection_validate(report):
    if not isinstance(report,dict) or set(report)!={'workers','missing'} or not isinstance(report['workers'],list) or not isinstance(report['missing'],list) or len(report['workers'])+len(report['missing'])>100:raise ValueError('Invalid worker report')
    ids=[]
    for row in report['workers']:
        if not isinstance(row,dict) or row.get('state') not in ('idle','running','paused','stale','stopped') or type(row.get('pause_requested')) is not bool or any(type(row.get(k)) is not int or row[k]<0 for k in ('last_seen','expires')):raise ValueError('Invalid worker row')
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
    if type(now) is not int or now<0:raise ValueError('Invalid time')
    return {r['id']:max(0,now-r['last_seen']) for r in selection_validate(report)['workers']}

def selection_expiring(report,*,now,within=30):
    if type(now) is not int or now<0 or type(within) is not int or within<0:raise ValueError('Invalid time')
    return tuple(r['id'] for r in selection_validate(report)['workers'] if r['state'] not in ('stopped','stale') and now<r['expires']<=now+within)

def selection_report(report):
    rows=selection_validate(report)
    return {'selected':len(rows['workers'])+len(rows['missing']),'found':len(rows['workers']),'missing':len(rows['missing']),'available':len(selection_available(rows)),'states':selection_counts(rows)}

def inspect_selection_capacity(db,actor,identities,authorize,*,minimum,now=None):
    report=worker_selection(db,actor,identities,authorize,now=now)
    selection_require_complete(report);selection_require_capacity(report,minimum)
    return selection_report(report)
