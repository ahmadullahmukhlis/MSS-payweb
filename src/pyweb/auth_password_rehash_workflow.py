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
