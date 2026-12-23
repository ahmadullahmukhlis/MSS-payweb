"""Cancel a pending agent run before a worker can claim it."""
import re,time
from sqlalchemy import update
from .persistent_agent_runs import AgentRuns,AgentRun
def cancel_pending_run(runs,owner,identity):
    if not isinstance(runs,AgentRuns):raise TypeError("AgentRuns required")
    if not isinstance(owner,str) or not 1<=len(owner)<=160 or not isinstance(identity,str) or not re.fullmatch(r"[a-f0-9]{32}",identity):raise ValueError("Invalid run")
    with runs.db.transaction() as s:
        return s.execute(update(AgentRun).where(AgentRun.owner==owner,AgentRun.id==identity,AgentRun.state=="pending")
            .values(state="failed",output='{"error":"Cancelled before execution"}',updated=int(time.time()))).rowcount==1

def cancel_identity(owner,identity):
    if not isinstance(owner,str) or not 1<=len(owner)<=160 or not isinstance(identity,str) or not re.fullmatch(r'[a-f0-9]{32}',identity):raise ValueError('Invalid run')
    return owner,identity

def cancel_selection(owner,identities):
    if not isinstance(identities,(tuple,list)) or not 1<=len(identities)<=100 or any(not isinstance(i,str) for i in identities) or len(set(identities))!=len(identities):raise ValueError('Invalid run selection')
    return tuple(sorted(cancel_identity(owner,i)[1] for i in identities))

def cancel_plan(runs,owner,identities,*,actor,authorize):
    from sqlalchemy import select
    from .orm_tools import sync_call
    ids=cancel_selection(owner,identities)
    if not isinstance(runs,AgentRuns):raise TypeError('Run service required')
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,owner,i) is not True for i in ids):raise PermissionError('Cancellation denied')
    with runs.db.transaction() as s:
        rows=s.execute(select(AgentRun.id,AgentRun.updated).where(AgentRun.owner==owner,AgentRun.id.in_(ids),AgentRun.state=='pending').order_by(AgentRun.id)).all()
    if len(rows)!=len(ids):raise LookupError('Pending run unavailable')
    return tuple({'id':i,'updated':t} for i,t in rows)

def validate_cancel_plan(owner,plan):
    if not isinstance(plan,(tuple,list)) or not 1<=len(plan)<=100 or any(not isinstance(v,dict) or set(v)!={'id','updated'} or type(v['updated']) is not int or v['updated']<0 for v in plan):raise ValueError('Invalid cancellation plan')
    cancel_selection(owner,[v['id'] for v in plan])
    return tuple(sorted((dict(v) for v in plan),key=lambda v:v['id']))

def cancel_plan_digest(owner,plan):
    import hashlib,json
    return hashlib.sha256(json.dumps([owner,validate_cancel_plan(owner,plan)],sort_keys=True,separators=(',',':')).encode()).hexdigest()

def cancel_plan_report(owner,plan):
    rows=validate_cancel_plan(owner,plan)
    return {'count':len(rows),'oldest_updated':min(r['updated'] for r in rows),'digest':cancel_plan_digest(owner,rows)}

def apply_cancel_plan(runs,owner,plan,*,actor,authorize,expected):
    import hmac
    from .orm_tools import sync_call
    rows=validate_cancel_plan(owner,plan)
    if not isinstance(runs,AgentRuns):raise TypeError('Run service required')
    if not isinstance(expected,str) or not expected.isascii() or not hmac.compare_digest(cancel_plan_digest(owner,rows),expected):raise ValueError('Plan changed')
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,owner,r['id']) is not True for r in rows):raise PermissionError('Cancellation denied')
    with runs.db.transaction() as s:
        for r in rows:
            changed=s.execute(update(AgentRun).where(AgentRun.owner==owner,AgentRun.id==r['id'],AgentRun.updated==r['updated'],AgentRun.state=='pending').values(state='failed',output='{"error":"Cancelled before execution"}',updated=int(time.time()))).rowcount
            if changed!=1:raise RuntimeError('Pending run changed')
    return len(rows)

def cancel_pending_batch(runs,owner,identities,*,actor,authorize):
    plan=cancel_plan(runs,owner,identities,actor=actor,authorize=authorize)
    return apply_cancel_plan(runs,owner,plan,actor=actor,authorize=authorize,expected=cancel_plan_digest(owner,plan))

def cancel_plan_before(owner,plan,cutoff):
    if type(cutoff) is not int or cutoff<0:raise ValueError('Invalid cutoff')
    return tuple(r for r in validate_cancel_plan(owner,plan) if r['updated']<cutoff)

def cancel_require_count(owner,plan,expected_count):
    if type(expected_count) is not int or not 1<=expected_count<=100:raise ValueError('Invalid expected count')
    rows=validate_cancel_plan(owner,plan)
    if len(rows)!=expected_count:raise ValueError('Cancellation count mismatch')
    return rows
