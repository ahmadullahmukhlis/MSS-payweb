from argon2.exceptions import VerificationError,InvalidHashError
from sqlalchemy import update
from .auth import User

def upgrade_hash(session,user_id,password,hasher,*,max_password_bytes=1024):
    if type(user_id) is not int or not 1<=user_id<2**63 or type(max_password_bytes) is not int or not 1<=max_password_bytes<=4096:raise ValueError("Invalid rehash policy")
    if not isinstance(password,str) or not 1<=len(password)<=256:raise ValueError("Invalid password")
    try:encoded=password.encode("utf-8")
    except UnicodeError:raise ValueError("Invalid password") from None
    if len(encoded)>max_password_bytes:raise ValueError("Invalid password")
    row=session.get(User,user_id)
    if row is None:return False
    old=row.password_hash
    if not isinstance(old,str) or not old:return False
    try:
        if hasher.verify(old,password) is not True:return False
        needs_upgrade=hasher.check_needs_rehash(old)
        if type(needs_upgrade) is not bool:return False
    except (VerificationError,InvalidHashError):return False
    if needs_upgrade:
        new=hasher.hash(password)
        if not isinstance(new,str) or not new or new==old:return False
        return session.execute(update(User).where(User.id==user_id,User.password_hash==old).values(password_hash=new)).rowcount==1
    return True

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
    if any(not callable(getattr(hasher,name,None)) for name in ("verify","check_needs_rehash","hash")):
        raise TypeError("Invalid password hasher")
    return hasher


def rehash_verify(hasher,stored,password,*,max_password_bytes=1024):
    rehash_validate_password(password,max_password_bytes=max_password_bytes)
    rehash_validate_hasher(hasher)
    if not isinstance(stored,str) or not stored:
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
    return state,hasher.hash(password) if state=="upgrade" else None


def rehash_compare_exchange(session,user_id,old,new):
    rehash_validate_policy(user_id,1024)
    if not all(isinstance(item,str) and item for item in (old,new)) or old==new:
        raise ValueError("Invalid hash replacement")
    return session.execute(update(User).where(User.id==user_id,User.password_hash==old).values(password_hash=new)).rowcount==1


def rehash_upgrade_checked(session,user_id,password,hasher,*,max_password_bytes=1024):
    rehash_validate_policy(user_id,max_password_bytes)
    rehash_validate_password(password,max_password_bytes=max_password_bytes)
    rehash_validate_hasher(hasher)
    row=session.get(User,user_id)
    if row is None:
        return False
    old=row.password_hash
    state,new=rehash_prepare(hasher,old,password,max_password_bytes=max_password_bytes)
    return state=="current" or (state=="upgrade" and rehash_compare_exchange(session,user_id,old,new))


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
    row=session.get(User,user_id)
    if row is None:return rehash_outcome("invalid")
    old=row.password_hash;state,new=rehash_prepare(hasher,old,password,max_password_bytes=max_password_bytes)
    if state in ("invalid","current"):return rehash_outcome(state)
    return rehash_outcome("upgraded",changed=True) if rehash_compare_exchange(session,user_id,old,new) else rehash_outcome("conflict")

def rehash_transaction_outcome(database,user_id,password,hasher,**options):
    with database.transaction() as session:return rehash_upgrade_outcome(session,user_id,password,hasher,**options)

def rehash_require_verified(outcome):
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
