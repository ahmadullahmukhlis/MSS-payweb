from fastapi import Depends,HTTPException
from pydantic import BaseModel,Field
from argon2.exceptions import VerificationError,InvalidHashError
from .auth import User
class Confirmation(BaseModel):
    password:str=Field(min_length=1,max_length=256)
def confirm_password(auth):
    def dependency(data:Confirmation,user=Depends(auth.current_user)):
        with auth.db.transaction() as s:
            row=s.get(User,user["id"])
            try:valid=auth.hasher.verify(row.password_hash if row else auth.dummy,data.password)
            except (VerificationError,InvalidHashError):valid=False
            if row is None or not valid:raise HTTPException(403,"Password confirmation failed")
        return user
    return dependency
