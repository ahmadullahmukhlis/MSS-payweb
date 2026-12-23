"""List active team invitations without exposing invitation token digests."""
import time
from sqlalchemy import select
from .teams import Teams,TeamInvite

def pending_invites(service,uid,team_id,*,after=None,limit=50,now=None):
    if not isinstance(service,Teams):raise TypeError("Teams required")
    if any(type(v) is not int or not 1<=v<2**63 for v in (uid,team_id)):
        raise ValueError("Invalid identity")
    if type(limit) is not int or not 1<=limit<=100:
        raise ValueError("Invalid page size")
    if after is not None and (not isinstance(after,str) or not 1<=len(after)<=254):
        raise ValueError("Invalid cursor")
    stamp=int(time.time()) if now is None else now
    if type(stamp) is not int or stamp<0:raise ValueError("Invalid time")
    with service.db.transaction() as s:
        service._team(s,team_id,uid,owner=True)
        stmt=select(TeamInvite.email,TeamInvite.role,TeamInvite.expires).where(
            TeamInvite.team_id==team_id,TeamInvite.expires>stamp)
        if after is not None:stmt=stmt.where(TeamInvite.email>after)
        rows=s.execute(stmt.order_by(TeamInvite.email).limit(limit+1)).all()
    return {"invitations":[{"email":e,"role":r,"expires":x} for e,r,x in rows[:limit]],
            "next_after":rows[limit-1][0] if len(rows)>limit else None}

from sqlalchemy import func,case

def invite_scope(service,session,uid,team_id):
    if not isinstance(service,Teams) or any(type(v) is not int or not 1<=v<2**63 for v in (uid,team_id)):
        raise ValueError("Invalid team identity")
    service._team(session,team_id,uid,owner=True)
    return TeamInvite.team_id==team_id

def invite_clock(now=None):
    stamp=int(time.time()) if now is None else now
    if type(stamp) is not int or not 0<=stamp<2**63: raise ValueError("Invalid time")
    return stamp

def invite_role_counts(service,uid,team_id,*,now=None):
    stamp=invite_clock(now)
    with service.db.transaction() as s:
        scope=invite_scope(service,s,uid,team_id)
        rows=dict(s.execute(select(TeamInvite.role,func.count()).where(scope,TeamInvite.expires>stamp).group_by(TeamInvite.role)).all())
    return {role:rows.get(role,0) for role in ("member","admin")}

def invite_expiry_counts(service,uid,team_id,*,now=None):
    stamp=invite_clock(now)
    with service.db.transaction() as s:
        scope=invite_scope(service,s,uid,team_id)
        total,active=s.execute(select(func.count(),func.coalesce(func.sum(case((TeamInvite.expires>stamp,1),else_=0)),0)).where(scope)).one()
    return {"active":active,"expired":total-active}

def invite_email(value):
    import re
    if not isinstance(value,str): raise ValueError("Invalid email")
    value=value.strip().casefold()
    if not 3<=len(value)<=254 or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+",value) or any(ord(c)<32 or ord(c)==127 for c in value): raise ValueError("Invalid email")
    return value

def invite_lookup(service,uid,team_id,email,*,now=None):
    stamp=invite_clock(now);email=invite_email(email)
    with service.db.transaction() as s:
        scope=invite_scope(service,s,uid,team_id)
        row=s.execute(select(TeamInvite.email,TeamInvite.role,TeamInvite.expires).where(scope,TeamInvite.email==email,TeamInvite.expires>stamp)).one_or_none()
    return None if row is None else {"email":row.email,"role":row.role,"expires":row.expires}

def invite_selected(service,uid,team_id,emails,*,now=None):
    if not isinstance(emails,(list,tuple)) or not 1<=len(emails)<=100: raise ValueError("Invalid selection")
    emails=tuple(invite_email(v) for v in emails)
    if len(set(emails))!=len(emails): raise ValueError("Duplicate emails")
    stamp=invite_clock(now)
    with service.db.transaction() as s:
        scope=invite_scope(service,s,uid,team_id)
        result={}
        for e,r,x in s.execute(select(TeamInvite.email,TeamInvite.role,TeamInvite.expires).where(scope,TeamInvite.email.in_(emails),TeamInvite.expires>stamp)):
            if e in result: raise RuntimeError("Duplicate active invitation")
            result[e]={"email":e,"role":r,"expires":x}
    return {e:result.get(e) for e in emails}

def invites_expiring(service,uid,team_id,*,within,now=None,limit=100):
    stamp=invite_clock(now)
    if type(within) is not int or not 1<=within<=604800 or type(limit) is not int or not 1<=limit<=100: raise ValueError("Invalid expiration window")
    with service.db.transaction() as s:
        scope=invite_scope(service,s,uid,team_id)
        rows=s.execute(select(TeamInvite.email,TeamInvite.role,TeamInvite.expires).where(scope,TeamInvite.expires>stamp,TeamInvite.expires<=stamp+within).order_by(TeamInvite.expires,TeamInvite.email).limit(limit+1)).all()
    return {"invitations":[{"email":e,"role":r,"expires":x} for e,r,x in rows[:limit]],"truncated":len(rows)>limit}

def invite_pages(service,uid,team_id,*,after=None,limit=50,max_pages=10,now=None):
    stamp=invite_clock(now)
    if type(max_pages) is not int or not 1<=max_pages<=100: raise ValueError("Invalid page budget")
    for _ in range(max_pages):
        page=pending_invites(service,uid,team_id,after=after,limit=limit,now=stamp)
        yield page
        cursor=page["next_after"]
        if cursor is None: return
        if after is not None and cursor<=after: raise RuntimeError("Invitation cursor did not advance")
        after=cursor

def invite_collect(service,uid,team_id,*,maximum=1000,**options):
    if type(maximum) is not int or not 1<=maximum<=10000: raise ValueError("Invalid inventory budget")
    rows=[];cursor=None
    for page in invite_pages(service,uid,team_id,**options):
        rows.extend(page["invitations"]);cursor=page["next_after"]
        if len(rows)>maximum: raise ValueError("Invitation inventory exceeds budget")
    return {"invitations":rows,"next_after":cursor,"complete":cursor is None}
