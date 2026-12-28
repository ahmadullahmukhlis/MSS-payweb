from sqlalchemy import update,select
from dataclasses import dataclass
from .orm_tools import sync_call
from .queue import Job

def reschedule(queue,job_id,available,*,actor,authorize,expected_available=None):
    validate_schedule(job_id,available)
    if expected_available is not None:validate_schedule(job_id,expected_available)
    if not callable(authorize):raise ValueError("Invalid schedule")
    if actor is None:return False
    with queue.db.transaction() as s:
        row=s.get(Job,job_id)
        if actor is None or not eligible_for_schedule(row) or sync_call(authorize,actor,row) is not True: return False
        original=row.available
        if expected_available is not None and original!=expected_available: return False
        return s.execute(update(Job).where(Job.id==job_id,Job.state=="pending",Job.group_id.is_(None),Job.lease_until.is_(None),Job.lease_token.is_(None),Job.available==original).values(available=available)).rowcount==1

def validate_schedule(job_id,available):
    if type(job_id) is not int or not 1<=job_id<2**63 or type(available) is not int or not 0<=available<=2147483647:raise ValueError("Invalid schedule")
    return job_id,available

def eligible_for_schedule(row):
    return row is not None and row.state=="pending" and row.group_id is None and row.lease_until is None and row.lease_token is None

def schedule_preview(queue,job_id,available,*,actor,authorize):
    validate_schedule(job_id,available)
    if actor is None or not callable(authorize):raise PermissionError("Schedule denied")
    with queue.db.transaction() as s:
        row=s.get(Job,job_id)
        if row is None or sync_call(authorize,actor,row) is not True:return {"id":job_id,"eligible":False}
        return {"id":job_id,"eligible":eligible_for_schedule(row),"previous":row.available,"target":available}

def schedule_delay(seconds,*,clock):
    import math
    if type(seconds) is not int or not 0<=seconds<=2592000:raise ValueError("Invalid delay")
    if not callable(clock):raise ValueError("Invalid clock")
    now=clock()
    if type(now) not in (int,float) or not 0<=now<=2147483647:raise ValueError("Invalid clock")
    return validate_schedule(1,math.ceil(now)+seconds)[1]

def validate_batch(items):
    if not isinstance(items,(list,tuple)) or not 1<=len(items)<=100:raise ValueError("Invalid batch")
    if any(not isinstance(row,(tuple,list)) or len(row)!=2 for row in items):raise ValueError("Invalid batch row")
    rows=tuple(validate_schedule(i,t) for i,t in items)
    if len({i for i,t in rows})!=len(rows):raise ValueError("Duplicate job ID")
    return rows

def preview_batch(queue,items,*,actor,authorize):
    return tuple(schedule_preview(queue,i,t,actor=actor,authorize=authorize) for i,t in validate_batch(items))

def reschedule_confirmed(queue,job_id,available,*,actor,authorize,confirmed):
    validate_schedule(job_id,available)
    if confirmed is not True or actor is None or not callable(authorize):raise PermissionError("Schedule denied")
    return reschedule(queue,job_id,available,actor=actor,authorize=authorize)

def reschedule_batch(queue,items,*,actor,authorize,confirmed):
    rows=validate_batch(items)
    if confirmed is not True or actor is None or not callable(authorize):raise PermissionError("Schedule denied")
    return tuple({"id":i,"applied":reschedule_confirmed(queue,i,t,actor=actor,authorize=authorize,confirmed=True)} for i,t in rows)

def schedule_report(results):
    rows=tuple(results)
    return {"count":len(rows),"applied":tuple(r["id"] for r in rows if r["applied"] is True),"skipped":tuple(r["id"] for r in rows if r["applied"] is not True)}

def reschedule_report(queue,items,**options):
    return schedule_report(reschedule_batch(queue,items,**options))


def schedule_change(job_id,expected_available,available):
    validate_schedule(job_id,available);validate_schedule(job_id,expected_available)
    return {'id':job_id,'expected':expected_available,'available':available}


def schedule_change_plan(items):
    if not isinstance(items,(tuple,list)) or not 1<=len(items)<=100:raise ValueError('Invalid plan')
    if any(not isinstance(row,(tuple,list)) or len(row)!=3 for row in items):raise ValueError("Invalid plan row")
    rows=tuple(schedule_change(*r) for r in items)
    if len({r['id'] for r in rows})!=len(rows):raise ValueError('Duplicate job ID')
    return rows


def schedule_plan_summary(items):
    rows=schedule_change_plan(items)
    return {'count':len(rows),'earlier':sum(r['available']<r['expected'] for r in rows),'later':sum(r['available']>r['expected'] for r in rows),'unchanged':sum(r['available']==r['expected'] for r in rows)}


def schedule_plan_delta(items):
    return tuple((r['id'],r['available']-r['expected']) for r in schedule_change_plan(items))


def schedule_plan_targets(items):
    return {r['id']:r['available'] for r in schedule_change_plan(items)}


def schedule_plan_expected(items):
    return {r['id']:r['expected'] for r in schedule_change_plan(items)}


def schedule_plan_reverse(items):
    return tuple((r['id'],r['available'],r['expected']) for r in schedule_change_plan(items))


def schedule_plan_changed(items):
    return tuple(r for r in schedule_change_plan(items) if r['expected']!=r['available'])


def schedule_plan_apply(queue,items,*,actor,authorize,confirmed):
    rows=schedule_change_plan(items)
    if actor is None or confirmed is not True or not callable(authorize):raise PermissionError('Schedule denied')
    return tuple({'id':r['id'],'applied':reschedule(queue,r['id'],r['available'],actor=actor,authorize=authorize,expected_available=r['expected'])} for r in rows)


def schedule_plan_report(queue,items,**options):
    return schedule_report(schedule_plan_apply(queue,items,**options))

def schedule_plan_limits(items,*,maximum_advance,maximum_delay):
    if any(type(v) is not int or v<0 for v in (maximum_advance,maximum_delay)):raise ValueError('Invalid limits')
    rows=schedule_change_plan(items)
    if any(not -maximum_advance<=r['available']-r['expected']<=maximum_delay for r in rows):raise ValueError('Schedule shift exceeds policy')
    return rows

def schedule_plan_digest(items):
    import hashlib,json
    return hashlib.sha256(json.dumps(schedule_change_plan(items),sort_keys=True).encode()).hexdigest()

def schedule_plan_verify(items,digest):
    import hmac
    rows=schedule_change_plan(items)
    import re
    if not isinstance(digest,str) or not re.fullmatch(r"[a-f0-9]{64}",digest) or not hmac.compare_digest(schedule_plan_digest(items),digest):raise ValueError('Plan mismatch')
    return rows

def schedule_plan_checkpoint(items):
    return {'items':schedule_change_plan(items),'digest':schedule_plan_digest(items)}

def schedule_plan_restore(document):
    if not isinstance(document,dict) or set(document)!={'items','digest'} or not isinstance(document['items'],(tuple,list)) or not 1<=len(document['items'])<=100:raise ValueError('Invalid document')
    rows=[]
    for v in document['items']:
        if not isinstance(v,dict) or set(v)!={'id','expected','available'}:raise ValueError('Invalid item')
        rows.append((v['id'],v['expected'],v['available']))
    schedule_plan_verify(rows,document['digest'])
    return tuple(rows)

def schedule_plan_atomic(queue,items,*,actor,authorize,confirmed):
    from .orm_tools import sync_call
    rows=schedule_change_plan(items)
    if actor is None or confirmed is not True or not callable(authorize):raise PermissionError('Schedule denied')
    with queue.db.transaction() as s:
        for r in rows:
            row=s.get(Job,r['id'])
            if not eligible_for_schedule(row) or row.available!=r['expected'] or sync_call(authorize,actor,row) is not True:raise RuntimeError('Schedule conflict')
        for r in rows:
            result=s.execute(update(Job).where(Job.id==r['id'],Job.state=='pending',Job.group_id.is_(None),Job.lease_until.is_(None),Job.lease_token.is_(None),Job.available==r['expected']).values(available=r['available']))
            if result.rowcount!=1:raise RuntimeError('Schedule conflict')
    return tuple(r['id'] for r in rows)

def schedule_plan_apply_checkpoint(queue,document,**options):
    return schedule_plan_atomic(queue,schedule_plan_restore(document),**options)

def schedule_plan_shift_total(items):
    return sum(abs(v) for _,v in schedule_plan_delta(items))

def schedule_plan_require_total(items,maximum):
    if type(maximum) is not int or maximum<0 or schedule_plan_shift_total(items)>maximum:raise ValueError('Shift budget exceeded')
    return schedule_change_plan(items)

def schedule_plan_admission_report(items,*,maximum_advance,maximum_delay):
    rows=schedule_change_plan(items)
    if any(type(v) is not int or v<0 for v in (maximum_advance,maximum_delay)):raise ValueError('Invalid limits')
    denied=tuple(r['id'] for r in rows if not -maximum_advance<=r['available']-r['expected']<=maximum_delay)
    return {**schedule_plan_summary(items),'denied':denied,'ready':not denied,'total_shift':schedule_plan_shift_total(items)}


@dataclass(frozen=True)
class PendingScheduleSnapshot:
    id:int
    name:str
    available:int
    attempts:int


def _checked_plan(items,maximum_advance,maximum_delay,maximum_total):
    rows=schedule_plan_limits(items,maximum_advance=maximum_advance,maximum_delay=maximum_delay)
    schedule_plan_require_total(items,maximum_total)
    # Job.available is SQL INTEGER on PostgreSQL.
    if any(not 0<=r["available"]<=2147483647 or not 0<=r["expected"]<=2147483647 for r in rows):
        raise ValueError("Schedule exceeds portable database timestamp range")
    return tuple(sorted(rows,key=lambda row:row["id"]))


def _checked_schedule_rows(session,rows,actor,authorize):
    ids=[r["id"] for r in rows]
    current={r.id:r for r in session.execute(
        select(Job.id,Job.name,Job.available,Job.attempts)
        .where(Job.id.in_(ids),Job.state=="pending",Job.group_id.is_(None),Job.lease_until.is_(None),Job.lease_token.is_(None)))}
    result=[]
    for row in rows:
        stored=current.get(row["id"])
        snapshot=None if stored is None else PendingScheduleSnapshot(
            stored.id,stored.name,stored.available,stored.attempts)
        allowed=snapshot is not None and sync_call(authorize,actor,snapshot) is True
        result.append((row,snapshot if allowed else None,
                       bool(allowed and snapshot.available==row["expected"])))
    return result


def checked_schedule_preview(queue,items,*,actor,authorize,maximum_advance=86400,
                             maximum_delay=86400,maximum_total=864000):
    if actor is None or not callable(authorize):raise PermissionError("Schedule denied")
    rows=_checked_plan(items,maximum_advance,maximum_delay,maximum_total)
    with queue.db.transaction() as session:
        checked=_checked_schedule_rows(session,rows,actor,authorize)
        report=tuple({"id":row["id"],"eligible":matches} for row,_,matches in checked)
    return {"ready":all(r["eligible"] for r in report),"jobs":report,
            "digest":schedule_plan_digest([(r["id"],r["expected"],r["available"]) for r in rows])}


def checked_schedule_apply(queue,items,*,actor,authorize,confirmed=False,digest,
                           maximum_advance=86400,maximum_delay=86400,maximum_total=864000):
    """Apply a reviewed, bounded schedule plan using detached policy inputs.

    The digest binds the sorted requested changes, not authorization. Every
    job is reauthorized and checked before any update is attempted.
    """
    if actor is None or confirmed is not True or not callable(authorize):
        raise PermissionError("Schedule denied")
    rows=_checked_plan(items,maximum_advance,maximum_delay,maximum_total)
    schedule_plan_verify([(r["id"],r["expected"],r["available"]) for r in rows],digest)
    class Conflict(Exception):pass
    try:
        with queue.db.transaction() as session:
            checked=_checked_schedule_rows(session,rows,actor,authorize)
            if not all(matches for _,_,matches in checked):raise Conflict()
            for row,snapshot,_ in checked:
                result=session.execute(update(Job).where(Job.id==snapshot.id,
                    Job.name==snapshot.name,Job.attempts==snapshot.attempts,
                    Job.state=="pending",Job.group_id.is_(None),Job.lease_until.is_(None),Job.lease_token.is_(None),Job.available==snapshot.available)
                    .values(available=row["available"]))
                if result.rowcount!=1:raise Conflict()
        return True
    except Conflict:
        return False

def schedule_snapshot(queue,items,*,actor,authorize):
    """Read eligible job metadata in one query; the policy receives no payload."""
    from sqlalchemy import select
    from .orm_tools import sync_call
    from types import MappingProxyType
    rows=validate_batch(items)
    if actor is None or not callable(authorize):raise PermissionError("Schedule denied")
    with queue.db.transaction() as s:
        found={row["id"]:dict(row) for row in s.execute(
            select(Job.id,Job.name,Job.available,Job.attempts).where(
                Job.id.in_([i for i,t in rows]),Job.state=="pending",
                Job.group_id.is_(None),Job.lease_token.is_(None),
                Job.lease_until.is_(None))).mappings()}
    if len(found)!=len(rows):raise LookupError("Schedule selection unavailable")
    plan=[]
    for identity,target in rows:
        row=found[identity]
        validate_schedule(identity,row["available"])
        if type(row["attempts"]) is not int or row["attempts"]<0:raise ValueError("Invalid job attempt")
        proposal={**row,"target":target}
        if sync_call(authorize,actor,MappingProxyType(proposal)) is not True:
            raise PermissionError("Schedule denied")
        plan.append(proposal)
    return tuple(plan)


def schedule_snapshot_digest(plan):
    import hashlib,json
    if not isinstance(plan,(tuple,list)) or not 1<=len(plan)<=100:
        raise ValueError("Invalid snapshot")
    rows=[]
    for row in plan:
        if not isinstance(row,dict) or set(row)!={"id","name","available","attempts","target"}:
            raise ValueError("Invalid snapshot row")
        validate_schedule(row["id"],row["available"])
        validate_schedule(row["id"],row["target"])
        if (not isinstance(row["name"],str) or not 1<=len(row["name"])<=200
                or type(row["attempts"]) is not int or row["attempts"]<0):
            raise ValueError("Invalid snapshot row")
        rows.append(dict(row))
    if len({r["id"] for r in rows})!=len(rows):raise ValueError("Duplicate job")
    return hashlib.sha256(json.dumps(rows,sort_keys=True,separators=(",",":")).encode()).hexdigest()


def schedule_snapshot_preview(queue,items,*,actor,authorize):
    plan=schedule_snapshot(queue,items,actor=actor,authorize=authorize)
    return {"plan":plan,"digest":schedule_snapshot_digest(plan)}


def schedule_snapshot_apply(queue,items,*,actor,authorize,expected):
    """Confirm the current snapshot and use one conditional update per target.

    A changed selected job rolls back the entire batch. This does not authorize
    or inspect job payloads; policy decisions must use the projected metadata.
    """
    import hmac,re
    from sqlalchemy import tuple_
    if not isinstance(expected,str) or not re.fullmatch(r"[a-f0-9]{64}",expected):
        raise ValueError("Invalid confirmation digest")
    preview=schedule_snapshot_preview(queue,items,actor=actor,authorize=authorize)
    if not hmac.compare_digest(expected,preview["digest"]):raise RuntimeError("Schedule changed")
    groups={}
    for row in preview["plan"]:
        groups.setdefault(row["target"],[]).append((row["id"],row["name"],row["available"],row["attempts"]))
    with queue.db.transaction() as s:
        for target,keys in groups.items():
            stmt=update(Job).where(Job.state=="pending",Job.group_id.is_(None),
                Job.lease_until.is_(None),Job.lease_token.is_(None),
                tuple_(Job.id,Job.name,Job.available,Job.attempts).in_(keys)).values(available=target)
            if s.execute(stmt.execution_options(synchronize_session=False)).rowcount!=len(keys):
                raise RuntimeError("Schedule changed")
    return tuple(row["id"] for row in preview["plan"])

