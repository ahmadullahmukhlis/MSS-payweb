from argon2.exceptions import VerificationError,InvalidHashError
from sqlalchemy import update,select
from sqlalchemy.orm import Session
from inspect import iscoroutinefunction
from collections.abc import Mapping

def _stored_hash(value):
    return isinstance(value,str) and 1<=len(value)<=4096 and value.isascii() and value.isprintable()

def _read_hash(session,user_id):
    if isinstance(session,Session):
        return session.scalar(select(User.password_hash).where(User.id==user_id))
    row=session.get(User,user_id)
    return None if row is None else row.password_hash

def _unchanged(session,user_id,old):
    return _read_hash(session,user_id)==old
from .auth import User

def upgrade_hash(session,user_id,password,hasher,*,max_password_bytes=1024):
    return rehash_upgrade_checked(session,user_id,password,hasher,max_password_bytes=max_password_bytes)

def rehash_validate_policy(user_id,max_password_bytes):
    if type(user_id) is not int or not 1<=user_id<2**63 or type(max_password_bytes) is not int or not 1<=max_password_bytes<=4096:
        raise ValueError("Invalid rehash policy")
    return user_id,max_password_bytes


def rehash_validate_password(password,*,max_password_bytes=1024):
    rehash_validate_policy(1,max_password_bytes)
    if not isinstance(password,str) or not 1<=len(password)<=256:
        raise ValueError("Invalid password")
    try:
        encoded=password.encode("utf-8")
    except UnicodeError:
        raise ValueError("Invalid password") from None
    if len(encoded)>max_password_bytes:
        raise ValueError("Invalid password")
    return password


def rehash_validate_hasher(hasher):
    if any(not callable(getattr(hasher,name,None)) or iscoroutinefunction(getattr(hasher,name,None)) for name in ("verify","check_needs_rehash","hash")):
        raise TypeError("Invalid password hasher")
    return hasher


def rehash_verify(hasher,stored,password,*,max_password_bytes=1024):
    rehash_validate_password(password,max_password_bytes=max_password_bytes)
    rehash_validate_hasher(hasher)
    if not _stored_hash(stored):
        return False
    try:
        return hasher.verify(stored,password) is True
    except (VerificationError,InvalidHashError):
        return False


def rehash_status(hasher,stored,password,*,max_password_bytes=1024):
    if not rehash_verify(hasher,stored,password,max_password_bytes=max_password_bytes):
        return "invalid"
    try:
        decision=hasher.check_needs_rehash(stored)
        if type(decision) is not bool:return "invalid"
        return "upgrade" if decision else "current"
    except (VerificationError,InvalidHashError):
        return "invalid"


def rehash_prepare(hasher,stored,password,*,max_password_bytes=1024):
    state=rehash_status(hasher,stored,password,max_password_bytes=max_password_bytes)
    if state!="upgrade":return state,None
    new=hasher.hash(password)
    if not _stored_hash(new) or new==stored:return "invalid",None
    return state,new


def rehash_compare_exchange(session,user_id,old,new):
    rehash_validate_policy(user_id,1024)
    if not all(_stored_hash(item) for item in (old,new)) or old==new:
        raise ValueError("Invalid hash replacement")
    return session.execute(update(User).where(User.id==user_id,User.password_hash==old).values(password_hash=new)).rowcount==1


def rehash_upgrade_checked(session,user_id,password,hasher,*,max_password_bytes=1024):
    rehash_validate_policy(user_id,max_password_bytes)
    rehash_validate_password(password,max_password_bytes=max_password_bytes)
    rehash_validate_hasher(hasher)
    old=_read_hash(session,user_id)
    if old is None:return False
    state,new=rehash_prepare(hasher,old,password,max_password_bytes=max_password_bytes)
    return state=="current" and _unchanged(session,user_id,old) or (state=="upgrade" and rehash_compare_exchange(session,user_id,old,new))


def rehash_upgrade_transaction(database,user_id,password,hasher,*,max_password_bytes=1024):
    with database.transaction() as session:
        return rehash_upgrade_checked(session,user_id,password,hasher,max_password_bytes=max_password_bytes)


def rehash_policy_report(*,max_password_bytes=1024):
    rehash_validate_policy(1,max_password_bytes)
    return {"max_password_bytes":max_password_bytes,"max_password_characters":256,"compare_exchange":True}

def rehash_outcome(state,*,changed=False):
    if state not in ("invalid","current","upgraded","conflict") or type(changed) is not bool or changed!=(state=="upgraded"):raise ValueError("Invalid rehash outcome")
    return {"state":state,"verified":state in ("current","upgraded"),"changed":changed}

def rehash_upgrade_outcome(session,user_id,password,hasher,*,max_password_bytes=1024):
    rehash_validate_policy(user_id,max_password_bytes);rehash_validate_password(password,max_password_bytes=max_password_bytes);rehash_validate_hasher(hasher)
    if not session.in_transaction():raise RuntimeError("Transaction required")
    old=_read_hash(session,user_id)
    if old is None:return rehash_outcome("invalid")
    state,new=rehash_prepare(hasher,old,password,max_password_bytes=max_password_bytes)
    if state=="invalid":return rehash_outcome(state)
    if state=="current":return rehash_outcome("current" if _unchanged(session,user_id,old) else "conflict")
    return rehash_outcome("upgraded",changed=True) if rehash_compare_exchange(session,user_id,old,new) else rehash_outcome("conflict")

def rehash_transaction_outcome(database,user_id,password,hasher,**options):
    with database.transaction() as session:return rehash_upgrade_outcome(session,user_id,password,hasher,**options)

def rehash_require_verified(outcome):
    if not isinstance(outcome,Mapping) or set(outcome)!={"state","verified","changed"} or type(outcome["verified"]) is not bool or type(outcome["changed"]) is not bool or outcome["state"] not in ("invalid","current","upgraded","conflict"):
        raise PermissionError("Credentials not verified")
    if rehash_outcome(outcome["state"],changed=outcome["changed"])!=outcome or not outcome["verified"]:raise PermissionError("Credentials not verified")
    return outcome

def rehash_login_gate(database,user_id,password,hasher,**options):
    return rehash_require_verified(rehash_transaction_outcome(database,user_id,password,hasher,**options))

def rehash_outcome_counts(outcomes):
    from collections import Counter
    rows=[]
    for row in outcomes:
        if rehash_outcome(row["state"],changed=row["changed"])!=row:raise ValueError("Invalid outcome")
        rows.append(row["state"])
        if len(rows)>10000:raise ValueError("Outcome budget exceeded")
    return dict(Counter(rows))

def rehash_observed_login(database,user_id,password,hasher,observe,**options):
    from .orm_tools import sync_call
    if not callable(observe) or iscoroutinefunction(observe):raise TypeError("Expected synchronous observer")
    result=rehash_transaction_outcome(database,user_id,password,hasher,**options)
    sync_call(observe,dict(result))
    return rehash_require_verified(result)

def rehash_login_service(database,hasher,**options):
    rehash_validate_hasher(hasher)
    return lambda user_id,password:rehash_login_gate(database,user_id,password,hasher,**options)

def rehash_conflict_retry(database,user_id,password,hasher,*,maximum=2,**options):
    if type(maximum) is not int or not 1<=maximum<=3:raise ValueError("Invalid retry budget")
    for _ in range(maximum):
        result=rehash_transaction_outcome(database,user_id,password,hasher,**options)
        if result["state"]!="conflict":return result
    return result

def rehash_public_login_result(outcome):
    return {"authenticated":rehash_require_verified(outcome)["verified"]}
