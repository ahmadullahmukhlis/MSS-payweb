from sqlalchemy import delete
from .accounts import AccountAction

def revoke_actions(session,user_id,purpose):
    if purpose not in ("verify-email","reset-password","mfa-enroll"):raise ValueError("Invalid action purpose")
    return session.execute(delete(AccountAction).where(AccountAction.user_id==user_id,AccountAction.purpose==purpose)).rowcount

from sqlalchemy import select,func
from itertools import islice
PURPOSES=("verify-email","reset-password","mfa-enroll")

def action_user_id(value):
    if type(value) is not int or not 1<=value<2**63:
        raise ValueError("Invalid account identity")
    return value

def action_purposes(values):
    if isinstance(values,(str,bytes)):
        raise ValueError("Expected purposes")
    rows=tuple(islice(values,4))
    if not 1<=len(rows)<=3 or any(v not in PURPOSES for v in rows) or len(set(rows))!=len(rows):
        raise ValueError("Invalid purpose selection")
    return rows

def action_cutoff(value):
    if type(value) is not int or not 0<=value<2**63:
        raise ValueError("Invalid cutoff")
    return value

def revoke_selected_actions(session,user_id,purposes):
    uid=action_user_id(user_id); names=action_purposes(purposes)
    return session.execute(delete(AccountAction).where(AccountAction.user_id==uid,AccountAction.purpose.in_(names))).rowcount

def revoke_expired_actions(session,user_id,*,now,purposes=PURPOSES):
    uid=action_user_id(user_id); names=action_purposes(purposes); stamp=action_cutoff(now)
    return session.execute(delete(AccountAction).where(AccountAction.user_id==uid,AccountAction.purpose.in_(names),AccountAction.expires<=stamp)).rowcount

def revoke_active_actions(session,user_id,*,now,purposes=PURPOSES):
    uid=action_user_id(user_id); names=action_purposes(purposes); stamp=action_cutoff(now)
    return session.execute(delete(AccountAction).where(AccountAction.user_id==uid,AccountAction.purpose.in_(names),AccountAction.expires>stamp)).rowcount

def action_expiry_summary(session,user_id,*,now,purposes=PURPOSES):
    from sqlalchemy import case
    uid=action_user_id(user_id); names=action_purposes(purposes); stamp=action_cutoff(now)
    stmt=select(AccountAction.purpose,func.count(),func.sum(case((AccountAction.expires>stamp,1),else_=0))).where(AccountAction.user_id==uid,AccountAction.purpose.in_(names)).group_by(AccountAction.purpose)
    rows={name:(total,active) for name,total,active in session.execute(stmt)}
    return {name:{"active":rows.get(name,(0,0))[1],"expired":rows.get(name,(0,0))[0]-rows.get(name,(0,0))[1]} for name in names}

def action_revoke_authorized(db,actor,user_id,purposes,authorize):
    from .orm_tools import sync_call
    uid=action_user_id(user_id); names=action_purposes(purposes)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,uid,name) is not True for name in names):
        raise PermissionError("Action revocation denied")
    with db.transaction() as session:
        return revoke_selected_actions(session,uid,names)

def action_expiry_inventory(session,user_id,purpose,*,now,limit=100):
    uid=action_user_id(user_id); action_purposes([purpose]); stamp=action_cutoff(now)
    if type(limit) is not int or not 1<=limit<=100:
        raise ValueError("Invalid limit")
    rows=session.execute(select(AccountAction.expires,func.count()).where(AccountAction.user_id==uid,AccountAction.purpose==purpose,AccountAction.expires>stamp).group_by(AccountAction.expires).order_by(AccountAction.expires).limit(limit+1)).all()
    return {"expirations":[{"expires":expiry,"count":count} for expiry,count in rows[:limit]],"truncated":len(rows)>limit}

def action_require_no_active(session,user_id,*,now,purposes=PURPOSES):
    rows=action_expiry_summary(session,user_id,now=now,purposes=purposes)
    if any(v["active"] for v in rows.values()):
        raise RuntimeError("Active account actions remain")
    return rows


def action_expiry_report(session,user_id,*,now,purposes=PURPOSES):
    """Return non-secret aggregate counts across the selected action purposes."""
    rows=action_expiry_summary(session,user_id,now=now,purposes=purposes)
    active=sum(row["active"] for row in rows.values())
    expired=sum(row["expired"] for row in rows.values())
    return {"purposes":rows,"active":active,"expired":expired,"total":active+expired,
            "active_purposes":tuple(key for key,row in rows.items() if row["active"]),
            "clear":active==0}
