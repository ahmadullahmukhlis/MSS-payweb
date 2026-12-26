import time
from sqlalchemy import select,delete
from .auth import Token

def prune_tokens(db,*,limit=500,clock=time.time,user_id=None,dry_run=False):
    if type(limit) is not int or not 1<=limit<=5000 or not callable(clock) or type(dry_run) is not bool or (user_id is not None and (type(user_id) is not int or not 1<=user_id<2**63)):raise ValueError("Invalid cleanup policy")
    stamp=clock()
    if type(stamp) not in (int,float) or not 0<=stamp<2**63:raise ValueError("Invalid clock")
    now=int(stamp)
    conditions=[Token.expires<=now]
    if user_id is not None:conditions.append(Token.user_id==user_id)
    with db.transaction() as s:
        ids=list(s.scalars(select(Token.digest).where(*conditions).order_by(Token.expires,Token.digest).limit(limit)))
        if dry_run:return len(ids)
        if not ids:return 0
        return s.execute(delete(Token).where(Token.digest.in_(ids),*conditions)).rowcount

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
        rows=s.execute(select(Token.user_id,func.count()).where(Token.expires<=cutoff).group_by(Token.user_id).order_by(Token.user_id).limit(limit+1)).all()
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
    cleanup_user(user_id)
    if confirmed is not True or actor is None or not callable(authorize) or sync_call(authorize,actor,user_id) is not True: raise PermissionError("Cleanup denied")
    return prune_tokens(db,limit=limit,clock=clock,user_id=user_id)

def expired_token_oldest(db,*,clock=time.time,user_id=None):
    from sqlalchemy import func
    with db.transaction() as s:
        return s.scalar(select(func.min(Token.expires)).where(*cleanup_conditions(cleanup_cutoff(clock),user_id)))

def expired_token_cleanup_report(db,*,limit=500,clock=time.time,user_id=None):
    cutoff=cleanup_cutoff(clock)
    plan=expired_token_plan(db,limit=limit,clock=lambda:cutoff,user_id=user_id)
    return {**plan,"oldest_expiry":expired_token_oldest(db,clock=lambda:cutoff,user_id=user_id)}


def prune_tokens_progress(db,*,limit=500,rounds=10,clock=time.time,user_id=None):
    """Use one cutoff for cleanup and subsequent backlog observation."""
    cutoff=cleanup_cutoff(clock)
    report=prune_token_rounds(db,limit=limit,rounds=rounds,clock=lambda:cutoff,user_id=user_id)
    remaining=expired_token_count(db,clock=lambda:cutoff,user_id=user_id)
    return {**report,"remaining":remaining,"complete":remaining==0}
