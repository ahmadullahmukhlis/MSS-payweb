import time
from sqlalchemy import select,delete
from .auth import Token

def _limit(value):
    if type(value) is not int or not 1<=value<=5000:raise ValueError("Invalid cleanup limit")
    return value

def _prune_session(session,conditions,limit,dry_run=False):
    ids=list(session.scalars(select(Token.digest).where(*conditions).order_by(Token.expires,Token.digest).limit(limit)))
    if dry_run:return len(ids)
    removed=0
    for offset in range(0,len(ids),500):
        removed+=session.execute(delete(Token).where(Token.digest.in_(ids[offset:offset+500]),*conditions)).rowcount
    return removed

def prune_tokens(db,*,limit=500,clock=time.time,user_id=None,dry_run=False):
    _limit(limit)
    if type(dry_run) is not bool:raise ValueError("Invalid cleanup policy")
    conditions=cleanup_conditions(cleanup_cutoff(clock),user_id)
    with db.transaction() as s:return _prune_session(s,conditions,limit,dry_run)

def cleanup_cutoff(clock=time.time):
    if not callable(clock): raise ValueError("Expected clock")
    value=clock()
    if type(value) not in (int,float) or not 0<=value<2**63: raise ValueError("Invalid clock")
    return int(value)

def cleanup_user(user_id):
    if user_id is not None and (type(user_id) is not int or not 1<=user_id<2**63): raise ValueError("Invalid user")
    return user_id

def cleanup_conditions(cutoff,user_id=None):
    if type(cutoff) is not int or not 0<=cutoff<2**63: raise ValueError("Invalid cutoff")
    cleanup_user(user_id)
    return (Token.expires<=cutoff,) if user_id is None else (Token.expires<=cutoff,Token.user_id==user_id)

def expired_token_count(db,*,clock=time.time,user_id=None):
    from sqlalchemy import func
    conditions=cleanup_conditions(cleanup_cutoff(clock),user_id)
    with db.transaction() as s:
        return s.scalar(select(func.count()).select_from(Token).where(*conditions))

def expired_token_plan(db,*,limit=500,clock=time.time,user_id=None):
    if type(limit) is not int or not 1<=limit<=5000: raise ValueError("Invalid limit")
    cutoff=cleanup_cutoff(clock)
    count=expired_token_count(db,clock=lambda:cutoff,user_id=user_id)
    return {"cutoff":cutoff,"eligible":count,"batch":min(count,limit),"remaining":max(0,count-limit)}

def expired_token_users(db,*,clock=time.time,limit=100):
    from sqlalchemy import func
    if type(limit) is not int or not 1<=limit<=1000: raise ValueError("Invalid limit")
    cutoff=cleanup_cutoff(clock)
    with db.transaction() as s:
        result=s.execute(select(Token.user_id,func.count()).where(Token.expires<=cutoff).group_by(Token.user_id).order_by(Token.user_id).limit(limit+1))
        try:rows=result.all()
        finally:result.close()
    if len(rows)>limit: raise ValueError("User inventory exceeds limit")
    return dict(rows)

def prune_token_rounds(db,*,limit=500,rounds=10,clock=time.time,user_id=None):
    if type(rounds) is not int or not 1<=rounds<=100 or type(limit) is not int or not 1<=limit<=5000: raise ValueError("Invalid cleanup budget")
    cutoff=cleanup_cutoff(clock);cleanup_user(user_id);counts=[]
    for _ in range(rounds):
        count=prune_tokens(db,limit=limit,clock=lambda:cutoff,user_id=user_id)
        counts.append(count)
        if count<limit: break
    return {"deleted":sum(counts),"rounds":tuple(counts),"cutoff":cutoff}

def prune_tokens_authorized(db,*,actor,authorize,user_id=None,confirmed=False,limit=500,clock=time.time):
    from .orm_tools import sync_call
    cleanup_user(user_id);_limit(limit)
    if confirmed is not True or actor is None or not callable(authorize) or sync_call(authorize,actor,user_id) is not True: raise PermissionError("Cleanup denied")
    return prune_tokens(db,limit=limit,clock=clock,user_id=user_id)

def expired_token_oldest(db,*,clock=time.time,user_id=None):
    from sqlalchemy import func
    with db.transaction() as s:
        return s.scalar(select(func.min(Token.expires)).where(*cleanup_conditions(cleanup_cutoff(clock),user_id)))

def expired_token_cleanup_report(db,*,limit=500,clock=time.time,user_id=None):
    from sqlalchemy import func
    _limit(limit);cutoff=cleanup_cutoff(clock)
    conditions=cleanup_conditions(cutoff,user_id)
    with db.transaction() as s:
        result=s.execute(select(func.count(),func.min(Token.expires)).where(*conditions))
        try:count,oldest=result.one()
        finally:result.close()
    return {"cutoff":cutoff,"eligible":count,"batch":min(count,limit),"remaining":max(0,count-limit),"oldest_expiry":oldest}


def prune_tokens_progress(db,*,limit=500,rounds=10,clock=time.time,user_id=None):
    """Use one cutoff for cleanup and subsequent backlog observation."""
    cutoff=cleanup_cutoff(clock)
    report=prune_token_rounds(db,limit=limit,rounds=rounds,clock=lambda:cutoff,user_id=user_id)
    remaining=expired_token_count(db,clock=lambda:cutoff,user_id=user_id)
    return {**report,"remaining":remaining,"complete":remaining==0}

def prune_users_authorized(db,user_ids,*,actor,authorize,confirmed=False,limit=500,total_limit=5000,clock=time.time,dry_run=False):
    """Prune a bounded, explicitly authorized selection in one transaction."""
    from .orm_tools import sync_call
    _limit(limit);_limit(total_limit)
    if not isinstance(user_ids,(list,tuple)) or not 1<=len(user_ids)<=100 or any(u is None for u in user_ids):raise ValueError("Invalid user inventory")
    ids=tuple(cleanup_user(u) for u in user_ids)
    if len(set(ids))!=len(ids) or type(dry_run) is not bool:raise ValueError("Invalid cleanup inventory")
    if actor is None or not callable(authorize) or (not dry_run and confirmed is not True) or any(sync_call(authorize,actor,u) is not True for u in ids):raise PermissionError("Cleanup denied")
    cutoff=cleanup_cutoff(clock);counts={};remaining=total_limit
    with db.transaction() as session:
        for user_id in ids:
            count=_prune_session(session,cleanup_conditions(cutoff,user_id),min(limit,remaining),dry_run) if remaining else 0
            counts[user_id]=count;remaining-=count
    return {"cutoff":cutoff,"dry_run":dry_run,"counts":counts,"total":sum(counts.values()),"budget_remaining":remaining}
