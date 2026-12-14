from fastapi import Depends,HTTPException
from pydantic import BaseModel,Field
from argon2.exceptions import VerificationError,InvalidHashError
from .auth import User
class Confirmation(BaseModel):
    password:str=Field(min_length=1,max_length=256)
def confirm_password(auth, *, limiter=None):
    # Use a separate account-key namespace; the default is shared by all
    # confirmation dependencies on this Auth instance.
    limiter = auth.limiter if limiter is None else limiter
    if not callable(getattr(limiter, 'allow', None)):
        raise TypeError('Password confirmation limiter required')
    def dependency(data:Confirmation,user=Depends(auth.current_user)):
        try:
            allowed = limiter.allow(f'confirm-password:{user["id"]}')
        except Exception:
            raise HTTPException(503, 'Password confirmation temporarily unavailable',
                                headers={'Cache-Control':'no-store'}) from None
        if allowed is not True:
            raise HTTPException(429, 'Too many confirmation attempts',
                                headers={'Cache-Control':'no-store'})
        with auth.db.transaction() as s:
            row=s.get(User,user["id"])
            try:valid=auth.hasher.verify(row.password_hash if row else auth.dummy,data.password)
            except (VerificationError,InvalidHashError):valid=False
            if row is None or not valid:raise HTTPException(403,"Password confirmation failed",headers={"Cache-Control":"no-store"})
        return user
    return dependency
