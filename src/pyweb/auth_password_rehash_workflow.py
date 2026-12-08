from argon2.exceptions import VerificationError,InvalidHashError
from sqlalchemy import update
from .auth import User

def upgrade_hash(session,user_id,password,hasher):
    if not isinstance(password,str) or not 1<=len(password)<=256:raise ValueError("Invalid password")
    row=session.get(User,user_id)
    if row is None:return False
    old=row.password_hash
    try:
        if not hasher.verify(old,password):return False
    except (VerificationError,InvalidHashError):return False
    if hasher.check_needs_rehash(old):
        return session.execute(update(User).where(User.id==user_id,User.password_hash==old).values(password_hash=hasher.hash(password))).rowcount==1
    return True
