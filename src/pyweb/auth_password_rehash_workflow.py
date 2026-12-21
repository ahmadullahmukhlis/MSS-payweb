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
        if not hasher.verify(old,password):return False
        needs_upgrade=hasher.check_needs_rehash(old)
    except (VerificationError,InvalidHashError):return False
    if needs_upgrade:
        new=hasher.hash(password)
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
        return "upgrade" if hasher.check_needs_rehash(stored) else "current"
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
